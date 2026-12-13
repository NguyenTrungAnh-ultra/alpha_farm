import json
import os
import pickle
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

import pytest
import requests

from llm_clients import OpenAIClient as oa
from llm_clients.OllamaClient import OllamaChatClient, OllamaReplyError
from strategy_workflows import BlueprintGeneration as bg, SearchConfigs as sc


FAKE_TOKEN = 'test-token-placeholder'
USAGE = {'prompt_tokens': 700, 'completion_tokens': 300, 'total_tokens': 1000}


def unexpected(*args, **kwargs):
    pytest.fail('Unexpected credential lookup or HTTP request.')


@pytest.fixture(autouse=True)
def guard_external_calls(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY', FAKE_TOKEN)
    monkeypatch.setattr(oa, 'dotenv_values', unexpected)
    monkeypatch.setattr(oa.requests, 'post', unexpected)


def response(status=200, reply='{"ideas": []}', finish_reason='stop'):
    result = requests.Response()
    result.status_code = status
    result.url = f'{oa.OPENAI_HOST}/v1/chat/completions'
    result._content = json.dumps({
        'model': oa.OPENAI_MODEL, 'system_fingerprint': 'fp_test', 'usage': USAGE,
        'choices': [{'message': {'content': reply}, 'finish_reason': finish_reason}],
    }).encode('utf-8')
    return result


def read_log(log_dir):
    raw = (log_dir / f'{os.getpid()}.jsonl').read_text(encoding='utf-8')
    assert FAKE_TOKEN not in raw
    return [json.loads(line) for line in raw.splitlines()]


def test_send_maps_options_and_logs_the_reply(tmp_path, monkeypatch):
    calls = []

    def post(url, *, json, headers, timeout, allow_redirects):
        calls.append((url, json, timeout, allow_redirects))
        assert headers == {'Authorization': f'Bearer {FAKE_TOKEN}'}
        return response()

    monkeypatch.setattr(oa.requests, 'post', post)
    client = oa.OpenAIChatClient.attach(tmp_path, run_label='wf|real|0|7|1', request_timeout=37)
    prompt = 'Return a JSON object.'
    reply = client.send(prompt, schema='json', options={
        'seed': 0, 'num_predict': 590, 'temperature': 0.9, 'num_ctx': 32768,
        'think': False, 'top_p': 0.9, 'top_k': 30, 'repeat_penalty': 1.2,
    })
    request_options = {'model': 'gpt-4.1-2025-04-14', 'temperature': 0.3, 'seed': 0, 'max_tokens': 590,
                       'response_format': {'type': 'json_object'}}
    assert calls == [('https://api.openai.com/v1/chat/completions',
                      {**request_options, 'messages': [{'role': 'user', 'content': prompt}]}, (10, 37), False)]
    entry, = read_log(tmp_path)
    stamp = datetime.fromisoformat(entry.pop('timestamp'))
    assert stamp.utcoffset() == timedelta(0)
    assert entry == {'run_label': 'wf|real|0|7|1', 'prompt': prompt, 'reply': reply, 'usage': USAGE,
                     'model': oa.OPENAI_MODEL, 'system_fingerprint': 'fp_test', 'finish_reason': 'stop',
                     'request_options': request_options, 'cost_usd': pytest.approx(
                         (700 * oa.INPUT_USD_PER_MILLION + 300 * oa.OUTPUT_USD_PER_MILLION) / 1_000_000)}


@pytest.mark.parametrize('finish_reason, reply, kind', [
    ('length', '{"ideas":', 'context_length'), ('stop', None, 'empty_reply'), ('stop', '  ', 'empty_reply'),
])
def test_strict_reply_errors_are_charged_and_logged(tmp_path, monkeypatch, finish_reason, reply, kind):
    monkeypatch.setattr(oa.requests, 'post', lambda *a, **k: response(reply=reply, finish_reason=finish_reason))
    client = oa.OpenAIChatClient(tmp_path, strict_reply=True)
    with pytest.raises(OllamaReplyError) as error:
        client.send('prompt')
    assert error.value.kind == kind
    entry, = read_log(tmp_path)
    assert entry['reply'] == (reply or '') and entry['finish_reason'] == finish_reason and entry['cost_usd'] > 0


@pytest.mark.parametrize('failures, status, attempts, delays', [
    ([429], 200, 2, [1]), ([requests.ConnectionError, 503], 200, 3, [1, 2]),
    ([], 400, 1, []), ([500] * 4, 500, 5, [1, 2, 4, 8]),
])
def test_http_retries_are_bounded(tmp_path, monkeypatch, failures, status, attempts, delays):
    pending = iter([*failures, status])
    payloads, sleeps = [], []

    def post(url, *, json, **kwargs):
        payloads.append(json)
        result = next(pending)
        if result is requests.ConnectionError:
            raise result('connection failed')
        return response(result)

    monkeypatch.setattr(oa.requests, 'post', post)
    monkeypatch.setattr(oa.time, 'sleep', sleeps.append)
    client = oa.OpenAIChatClient.attach(tmp_path)
    if status == 200:
        assert client.send('prompt', options={'seed': 20}) == '{"ideas": []}'
        assert len(read_log(tmp_path)) == 1
    else:
        with pytest.raises(requests.HTTPError) as error:
            client.send('prompt', options={'seed': 20})
        assert error.value.response.status_code == status
        assert list(tmp_path.glob('*.jsonl')) == []
    assert len(payloads) == attempts and sleeps == delays
    assert all(payload == payloads[0] for payload in payloads)
    assert 'response_format' not in payloads[0] and payloads[0]['seed'] == 20


@pytest.mark.parametrize('status, body', [(401, '{}'), (403, '{}'), (429, '{"error": {"code": "insufficient_quota"}}')])
def test_key_or_balance_refusal_stops_the_run(tmp_path, monkeypatch, status, body):
    attempts = []

    def post(url, **kwargs):
        attempts.append(url)
        result = response(status)
        result._content = body.encode('utf-8')
        return result

    monkeypatch.setattr(oa.requests, 'post', post)
    monkeypatch.setattr(oa.time, 'sleep', lambda seconds: None)
    with pytest.raises(oa.OpenAIRunError) as error:
        oa.OpenAIChatClient.attach(tmp_path).send('prompt')
    assert len(attempts) == 1 and FAKE_TOKEN not in str(error.value)


def test_cap_counts_every_worker_log_before_sending(tmp_path):
    (tmp_path / '1.jsonl').write_text('{"cost_usd": 1.10}\n{"cost_usd": 0.19}\n', encoding='utf-8')
    (tmp_path / '2.jsonl').write_text('{"cost_usd": 1.20}\n', encoding='utf-8')
    with pytest.raises(oa.OpenAIBudgetExceeded, match=r'\$2.4900 logged'):
        oa.OpenAIChatClient.attach(tmp_path).send('prompt', options={'num_predict': 16384})


def test_concurrent_requests_share_the_cap(tmp_path, monkeypatch):
    monkeypatch.setattr(oa.requests, 'post', lambda *a, **k: response())
    clients = [oa.OpenAIChatClient.attach(tmp_path, max_usd=0.005) for _ in range(2)]

    def send(client):
        try:
            return client.send('prompt', options={'num_predict': 400})
        except oa.OpenAIBudgetExceeded:
            return None

    with ThreadPoolExecutor(2) as pool:
        assert list(pool.map(send, clients)).count(None) == 1
    assert len(read_log(tmp_path)) == 1


def test_log_write_failure_is_fatal(tmp_path, monkeypatch):
    def fail_sync(fd):
        raise OSError('disk failure')

    monkeypatch.setattr(oa.requests, 'post', lambda *a, **k: response())
    monkeypatch.setattr(oa.os, 'fsync', fail_sync)
    with pytest.raises(oa.OpenAIRunError, match='Cannot write the OpenAI call log'):
        oa.OpenAIChatClient.attach(tmp_path).send('prompt')


def test_key_falls_back_to_a_local_dotenv_dict(tmp_path, monkeypatch):
    monkeypatch.delenv('OPENAI_API_KEY')
    monkeypatch.setattr(oa, 'dotenv_values', lambda path, **kwargs: {})
    client = oa.OpenAIChatClient.attach(tmp_path)
    with pytest.raises(oa.OpenAIRunError, match='Set OPENAI_API_KEY'):
        client.send('prompt')

    def dotenv(path, *, interpolate):
        assert path == oa.PROJECT_ROOT / '.env' and not interpolate
        return {'OPENAI_API_KEY': FAKE_TOKEN}

    def post(url, *, headers, **kwargs):
        assert headers == {'Authorization': f'Bearer {FAKE_TOKEN}'}
        return response()

    monkeypatch.setattr(oa, 'dotenv_values', dotenv)
    monkeypatch.setattr(oa.requests, 'post', post)
    client.send('prompt')
    assert 'OPENAI_API_KEY' not in os.environ


def test_client_dispatch_and_picklable_worker_spec(tmp_path, monkeypatch):
    models = []

    def setup(client):
        models.append(client.model)
        client.model = 'custom'

    monkeypatch.setattr(OllamaChatClient, '_setup', setup)
    log_dir = tmp_path / 'openai_calls'
    parent = bg.create_chat(oa.OPENAI_MODEL_KEY, log_dir=log_dir, max_usd=1.20, run_label='trial')
    spec = sc.llm_spec(parent, oa.OPENAI_MODEL_KEY)
    worker = sc.create_worker_chat(pickle.loads(pickle.dumps(spec)))
    assert isinstance(parent, oa.OpenAIChatClient) and isinstance(worker, oa.OpenAIChatClient)
    assert (worker.model, worker.host, worker.log_dir, worker.max_usd, worker.run_label) == (
        oa.OPENAI_MODEL, oa.OPENAI_HOST, log_dir, 1.20, 'trial')
    assert worker.request_timeout == bg.BATCH_REQUEST_TIMEOUT_S
    assert models == [] and not log_dir.exists()

    parent = bg.create_chat('ollama-local')
    spec = sc.llm_spec(parent, 'ollama-local')
    assert spec == {'model_key': 'ollama-local', 'name': 'custom', 'host': 'http://localhost:11434'}
    worker = sc.create_worker_chat(spec)
    assert isinstance(worker, OllamaChatClient) and worker.model == 'custom' and worker.host == spec['host']
    assert models == ['qwen3.5:4b'] and bg.ollama_model_name('ollama-9b') == 'qwen3.5:9b'


@pytest.mark.parametrize('correction', [False, True])
def test_feedback_uses_json_mode_and_propagates_cap(tmp_path, monkeypatch, correction):
    calls = []

    def post(url, *, json, **kwargs):
        calls.append(json)
        return response(reply='{"ideas": [{"macro_blueprint": "invalid()"}]}')

    monkeypatch.setattr(oa.requests, 'post', post)
    client = oa.OpenAIChatClient.attach(tmp_path, max_usd=0.14 if correction else 0.12)
    scored = [{'expression': 'ts_mean(pv_close)', 'reward': 1.0, 'rank_ic': 0.01}]
    if correction:
        def stop_next_request(estimate):
            if calls:
                raise oa.OpenAIBudgetExceeded('Correction would exceed the cap.')

        monkeypatch.setattr(client, '_check_budget', stop_next_request)
    with pytest.raises(oa.OpenAIBudgetExceeded):
        bg.generate_feedback_blueprints(client, 10, scored, [], options={'seed': 77}, model=oa.OPENAI_MODEL_KEY)
    if correction:
        call, = calls
        assert call['response_format'] == {'type': 'json_object'}
        assert 'JSON' in call['messages'][0]['content'] and call['seed'] == 77
        assert call['max_tokens'] == bg.MAX_GENERATED_TOKENS
    else:
        assert calls == []
