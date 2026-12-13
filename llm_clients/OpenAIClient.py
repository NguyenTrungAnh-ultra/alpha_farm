"""Chat Completions client with a shared budget and a local record of every reply."""

import json
import math
import os
import sqlite3
import time
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path

import requests
from dotenv import dotenv_values

from llm_clients.OllamaClient import CONNECT_TIMEOUT_S, DEFAULT_REQUEST_TIMEOUT_S, OllamaReplyError

OPENAI_MODEL_KEY = 'openai-gpt-4.1'
OPENAI_MODEL = 'gpt-4.1-2025-04-14'
OPENAI_HOST = 'https://api.openai.com'
DEFAULT_MAX_USD = 2.50
DEFAULT_MAX_TOKENS = 16384
MAX_ATTEMPTS = 5
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# USD per million tokens.
INPUT_USD_PER_MILLION = 2.00
OUTPUT_USD_PER_MILLION = 8.00


class OpenAIRunError(RuntimeError):
    """A credential or accounting failure that must stop the run."""


class OpenAIBudgetExceeded(OpenAIRunError):
    """The next request could exceed the shared USD cap."""


def _cost_usd(prompt_tokens: int, completion_tokens: int) -> float:
    return (prompt_tokens * INPUT_USD_PER_MILLION + completion_tokens * OUTPUT_USD_PER_MILLION) / 1_000_000


def _api_key() -> str:
    key = os.environ.get('OPENAI_API_KEY')
    if not key:
        key = dotenv_values(PROJECT_ROOT / '.env', interpolate=False).get('OPENAI_API_KEY')
    if not key:
        raise OpenAIRunError('Set OPENAI_API_KEY in the environment or the project .env file.')
    return key


class OpenAIChatClient:
    def __init__(self, log_dir: str | Path = 'openai_calls', max_usd: float = DEFAULT_MAX_USD,
                 run_label: str | None = None, verbose: bool = False,
                 request_timeout: float = DEFAULT_REQUEST_TIMEOUT_S, strict_reply: bool = False):
        if not math.isfinite(max_usd) or max_usd < 0:
            raise ValueError('The OpenAI USD cap must be finite and non-negative.')
        self.model = OPENAI_MODEL
        self.host = OPENAI_HOST
        self.request_timeout = request_timeout
        self.strict_reply = strict_reply
        self.verbose = verbose
        self.log_dir = Path(log_dir)
        self.max_usd = max_usd
        self.run_label = run_label

    @classmethod
    def attach(cls, log_dir: str | Path, max_usd: float = DEFAULT_MAX_USD, run_label: str | None = None,
               verbose: bool = False, request_timeout: float = DEFAULT_REQUEST_TIMEOUT_S) -> 'OpenAIChatClient':
        return cls(log_dir, max_usd, run_label, verbose, request_timeout)

    @contextmanager
    def _budget_lock(self):
        # Hold an OS-backed lock until the reply is recorded so workers cannot spend the same balance.
        try:
            self.log_dir.mkdir(parents=True, exist_ok=True)
            lock = sqlite3.connect(self.log_dir / '.budget.sqlite3', timeout=self.request_timeout)
        except (OSError, sqlite3.Error) as exc:
            raise OpenAIRunError(f'Cannot open the OpenAI call ledger in {self.log_dir}.') from exc
        with closing(lock):
            try:
                lock.execute('BEGIN EXCLUSIVE')
            except sqlite3.Error as exc:
                raise OpenAIRunError(f'Cannot lock the OpenAI call ledger in {self.log_dir}.') from exc
            yield

    def _check_budget(self, estimated_usd: float) -> None:
        def logged_costs():
            for path in self.log_dir.glob('*.jsonl'):
                with path.open(encoding='utf-8') as log:
                    for line in log:
                        cost = float(json.loads(line)['cost_usd'])
                        if not math.isfinite(cost) or cost < 0:
                            raise ValueError('Invalid call cost.')
                        yield cost

        try:
            spent_usd = math.fsum(logged_costs())
        except (OSError, ValueError, TypeError, KeyError) as exc:
            raise OpenAIRunError(f'Cannot read the OpenAI call ledger in {self.log_dir}.') from exc
        if spent_usd + estimated_usd > self.max_usd:
            raise OpenAIBudgetExceeded(f'OpenAI USD cap ${self.max_usd:.2f}: ${spent_usd:.4f} logged plus '
                                       f'up to ${estimated_usd:.4f} for the next request.')

    def _record_reply(self, data: dict, prompt: str, request_options: dict, estimated_usd: float) -> str:
        choice = data['choices'][0]
        reply = choice['message'].get('content') or ''
        finish_reason = choice.get('finish_reason')
        usage = {name: (data.get('usage') or {}).get(name)
                 for name in ('prompt_tokens', 'completion_tokens', 'total_tokens')}
        cost = estimated_usd
        if usage['prompt_tokens'] is not None and usage['completion_tokens'] is not None:
            cost = _cost_usd(usage['prompt_tokens'], usage['completion_tokens'])
        record = {
            'timestamp': datetime.now(timezone.utc).isoformat(), 'run_label': self.run_label,
            'prompt': prompt, 'reply': reply, 'usage': usage, 'model': data.get('model'),
            'system_fingerprint': data.get('system_fingerprint'), 'finish_reason': finish_reason,
            'request_options': request_options, 'cost_usd': cost,
        }
        path = self.log_dir / f'{os.getpid()}.jsonl'
        try:
            with path.open('a', encoding='utf-8') as log:
                log.write(json.dumps(record, ensure_ascii=False) + '\n')
                log.flush()
                os.fsync(log.fileno())
        except OSError as exc:
            raise OpenAIRunError(f'Cannot write the OpenAI call log {path}.') from exc

        if self.strict_reply:
            if finish_reason == 'length':
                raise OllamaReplyError('context_length', 'OpenAI reply reached the output token limit.')
            if not reply.strip():
                raise OllamaReplyError('empty_reply', 'OpenAI reply has no response text.')
        return reply

    def send(self, prompt: str, schema=None, options: dict | None = None) -> str:
        options = options or {}
        # Match the Modelfile temperature, map the output cap, and keep only the shared seed option.
        max_tokens = options.get('num_predict')
        request_options = {'model': self.model, 'temperature': 0.3,
                           'max_tokens': DEFAULT_MAX_TOKENS if max_tokens is None else max_tokens}
        if options.get('seed') is not None:
            request_options['seed'] = options['seed']
        if schema is not None:
            request_options['response_format'] = {'type': 'json_object'}
        payload = {**request_options, 'messages': [{'role': 'user', 'content': prompt}]}
        headers = {'Authorization': f'Bearer {_api_key()}'}
        estimate = _cost_usd(math.ceil(len(prompt) / 3), request_options['max_tokens'])

        for attempt in range(1, MAX_ATTEMPTS + 1):
            with self._budget_lock():
                self._check_budget(estimate)
                try:
                    response = requests.post(f'{self.host}/v1/chat/completions', json=payload, headers=headers,
                                             timeout=(CONNECT_TIMEOUT_S, self.request_timeout), allow_redirects=False)
                except requests.ConnectionError:
                    if attempt == MAX_ATTEMPTS:
                        raise
                else:
                    status = response.status_code
                    # Without this, a bad key or an empty balance looks like a failed feedback round and every
                    # run would quietly fall back to the frozen blueprints.
                    if status in (401, 403) or (status == 429 and 'insufficient_quota' in response.text):
                        raise OpenAIRunError(f'OpenAI refused the request (HTTP {status}): check the key or balance.')
                    retryable = status == 429 or 500 <= status < 600
                    if not retryable or attempt == MAX_ATTEMPTS:
                        response.raise_for_status()
                        return self._record_reply(response.json(), prompt, request_options, estimate)
            time.sleep(2 ** (attempt - 1))
