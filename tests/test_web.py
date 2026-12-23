import json
import math

import numpy as np
import pandas as pd
import pytest
from scipy.stats import fisher_exact

pytest.importorskip('fastapi')
pytest.importorskip('httpx')
from fastapi.testclient import TestClient

from strategy_workflows import RunPlantedSignal as planted_run
from strategy_workflows import RunRQ1 as rq
from strategy_workflows import Statistics as st
from strategy_workflows.GrammarSize import count_completions, count_grammar
from strategy_workflows.PlantedSignal import Segments, formula_to_dict, mean_reversion_formula
from strategy_workflows.SearchConfigs import BudgetPlan
from strategy_workflows.SemanticCompiler import SemanticCompiler
from web import app as web_app
from web import method as web_method
from web import planted as web_planted
from web import rq1 as web_rq1
from web import system as web_system
from web import thesis
from web import walkforward as web_walkforward

TINY = Segments(search_start='2020-01-01', train_end='2020-01-07', search_end='2020-01-12', eval_end='2020-01-17')
FOLDER = web_planted.THESIS_PLANTED_DIR
BUDGETS = (10_000, 50_000, 100_000)
BLUEPRINTS = [{'name': 'HighVolMeanReversion', 'macro_blueprint': 'not_(greater_than(ts_max(?), ts_mean(?)))'},
              {'name': 'Spread', 'macro_blueprint': 'sub(ts_mean(?), ts_min(?))'}]

# Near-recovery counts out of 10 seeds per (configuration, A, IC) at the last budget; other cells are 0.
NEAR_100K = {
    ('llm_mcts', 'A1'): {0.0: 0, 0.05: 2, 0.1: 6}, ('llm_mcts', 'A2'): {0.0: 0, 0.05: 0, 0.1: 1},
    ('llm_mcts', 'A3'): {0.0: 0, 0.05: 1, 0.1: 7}, ('llm_mcts', 'A4'): {0.0: 1, 0.05: 1, 0.1: 2},
    ('mcts_only', 'A1'): {0.0: 0, 0.05: 1, 0.1: 2}, ('mcts_only', 'A2'): {0.0: 0, 0.05: 0, 0.1: 1},
    ('mcts_only', 'A3'): {0.0: 0, 0.05: 1, 0.1: 3}, ('mcts_only', 'A4'): {0.0: 0, 0.05: 0, 0.1: 0},
}


def checkpoint_frame(near_last=NEAR_100K, seeds=10):
    """checkpoints.csv rows in the layout of RunRQ1; earlier budgets get half of the last budget's count."""
    rows = []
    for (config, name), levels in near_last.items():
        for ic, last in levels.items():
            for budget in BUDGETS:
                k = last if budget == BUDGETS[-1] else last // 2
                for seed in range(1, seeds + 1):
                    hit = seed <= k
                    rows.append({'config': config, 'ic': ic, 'run_formula': '' if ic == 0 else name, 'seed': seed,
                                 'a': name, 'budget': budget, 'near': hit, 'best_corr_top5': 0.5, 'closest_corr': 0.6,
                                 'touched': hit, 'touch_iterations': 500.0 * seed if hit else np.nan,
                                 'touch_evaluations': 500.0 * seed if hit else np.nan,
                                 'touch_wall_s': 10.0 * seed if hit else np.nan})
    return pd.DataFrame(rows)


def formulas_json():
    base = formula_to_dict(mean_reversion_formula())
    kinds = {'A1': 'classical', 'A2': 'classical', 'A3': 'random', 'A4': 'random'}
    return {name: dict(base, selection={'kind': kind, 'adf_p': 1e-6 * (i + 1), 'crowding_share': 0.002 * (i + 1)})
            for i, (name, kind) in enumerate(kinds.items())}


def coverage_json():
    empty = {'fits_depth_limit': True, 'in_region': False, 'expressing': [], 'verbatim': [], 'completions': {},
             'smallest': None}
    inside = dict(empty, in_region=True, expressing=['IndexArgmaxDiff'], completions={'IndexArgmaxDiff': 10230692},
                  smallest={'name': 'IndexArgmaxDiff', 'completions': 10230692})
    return {'blueprints_file': 'blueprints.json', 'formulas': {'A1': empty, 'A2': empty, 'A3': empty, 'A4': inside}}


def write_formulas(root):
    folder = root / FOLDER
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'planted_formulas.json').write_text(json.dumps(formulas_json()))
    (folder / 'coverage.json').write_text(json.dumps(coverage_json()))
    (folder / 'segments.json').write_text(json.dumps(TINY.to_dict()))
    return folder


def write_rq1(root, near_last=NEAR_100K):
    """The four tables of `rq1 summary`, produced by the real writers from synthetic checkpoints."""
    folder = write_formulas(root)
    checkpoints = checkpoint_frame(near_last)
    checkpoints.to_csv(folder / 'checkpoints.csv', index=False)
    rq.summarize_checkpoints(checkpoints).to_csv(folder / 'summary.csv', index=False)
    rq.primary_tests(checkpoints).to_csv(folder / 'primary_tests.csv', index=False)
    rq.detection_thresholds(checkpoints).to_csv(folder / 'detection_thresholds.csv', index=False)
    rq.first_touch_table(checkpoints).to_csv(folder / 'first_touch.csv', index=False)
    return folder


def write_comparison(root, rows=None):
    folder = root / 'walkforward'
    folder.mkdir(parents=True, exist_ok=True)
    rows = rows or [
        {'config': 'mcts_only', 'n_days': 877, 'sharpe_reference': 0.80, 'sharpe_config': 0.30, 'difference': 0.50,
         'ci_low': -0.40, 'ci_high': 1.30, 'rho': 0.55},
        {'config': 'buy_hold', 'n_days': 877, 'sharpe_reference': 0.80, 'sharpe_config': -0.20, 'difference': 1.00,
         'ci_low': 0.20, 'ci_high': 1.90, 'rho': 0.10}]
    pd.DataFrame(rows, columns=['config', 'n_days', 'sharpe_reference', 'sharpe_config', 'difference', 'ci_low',
                                'ci_high', 'rho']).to_csv(folder / 'comparison.csv', index=False)


def write_blueprint_set(root):
    path = root / web_method.BLUEPRINT_SET
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps(BLUEPRINTS))


@pytest.fixture
def results(tmp_path):
    write_rq1(tmp_path)
    write_comparison(tmp_path)
    write_blueprint_set(tmp_path)
    return tmp_path


@pytest.fixture
def client(results):
    return TestClient(web_app.create_app(str(results)))


ALL_PAGES = ['/', '/data', '/method', '/results/planted', '/results/planted/illustration', '/results/placebo',
             '/results/rq1', '/results/walkforward', '/thesis', '/system']
CHAPTER_PAGES = ['/results/planted', '/results/placebo', '/results/rq1', '/results/walkforward']


@pytest.mark.parametrize('url', ALL_PAGES)
def test_every_page_renders(client, url):
    assert client.get(url).status_code == 200


@pytest.mark.parametrize('url', ALL_PAGES)
def test_pages_render_without_result_folder(tmp_path, url):
    page = TestClient(web_app.create_app(str(tmp_path))).get(url)
    assert page.status_code == 200
    assert 'nan' not in page.text.lower().replace('nhận', '').replace('finance', '') or url == '/system'


def test_pipeline_redirects_to_method(client):
    response = client.get('/pipeline', follow_redirects=False)
    assert response.status_code in (302, 307) and response.headers['location'] == '/method'


# --------------------------------------------------------------------------- shared statistics


def test_web_and_runner_share_the_stats_helpers():
    assert web_planted.wilson_interval is st.wilson_interval and rq.wilson_interval is st.wilson_interval
    assert web_planted.fisher_p_greater is st.fisher_p_greater and rq.fisher_p_greater is st.fisher_p_greater
    assert rq.detection_threshold is st.detection_threshold and thesis.FISHER_ALPHA == st.FISHER_ALPHA


# --------------------------------------------------------------------------- planted chapter (RQ2)


def test_planted_page_with_only_the_signals_shows_the_rest_pending(tmp_path):
    write_formulas(tmp_path)           # what the results folder holds before any search has run
    page = TestClient(web_app.create_app(str(tmp_path))).get('/results/planted')
    text = page.text.replace('&#39;', "'")
    assert page.status_code == 200
    for label in ('Bảng 4.1', 'Bảng 4.2', 'Bảng 4.3', 'Hình 4.1', 'RQ2'):
        assert label in text
    assert 'ts_mean(' in text and 'kinh điển' in text and 'lạ (sinh ngẫu nhiên)' in text
    assert text.count('main.py rq1 search') == 3              # the three result items say what to run
    assert 'Giá trị hiện tại: chưa có' in text.replace('</b>', '').replace('<b>', '')
    assert 'Traceback' not in text and 'nan' not in text.lower().replace('nhận', '')


def test_signals_table_reads_type_operators_crowding_and_adf(tmp_path):
    write_formulas(tmp_path)
    rows = {r['name']: r for r in web_planted.read_formulas(str(tmp_path / FOLDER))}
    assert set(rows) == {'A1', 'A2', 'A3', 'A4'}
    assert rows['A1']['kind'] == 'classical' and rows['A3']['kind'] == 'random'
    assert rows['A2']['crowding_share'] == pytest.approx(0.004) and rows['A4']['adf_p'] == pytest.approx(4e-6)
    assert rows['A1']['n_operators'] == 2          # the stored tree is the mean-reversion fixture
    reading = thesis.reading_signals(list(rows.values()))
    assert '2 tín hiệu kinh điển (A1, A2) và 2 tín hiệu lạ (A3, A4)' in reading
    assert 'độ đông cao nhất là 0.80% (A4)' in reading and 'p ADF lớn nhất là 4e-06 (A4)' in reading


def test_planted_page_never_mentions_the_history_of_the_signals(client):
    text = client.get('/results/planted').text
    for word in ('thay', 'trượt', 'planted_window1', 'một lần', 'reward_mode', 'soft', 'gated'):
        assert word not in text.replace('thay đổi', '')


def test_detection_threshold_is_computed_from_fixture_counts(client, results):
    p_a1 = {ic: fisher_exact([[k, 10 - k], [0, 10]], alternative='greater')[1] for ic, k in ((0.05, 2), (0.1, 6))}
    assert p_a1[0.05] == pytest.approx(0.2368, abs=1e-4) and p_a1[0.1] == pytest.approx(0.0054, abs=1e-4)
    detection = {r['a']: r for r in web_planted.read_detection(str(results / FOLDER))}
    assert detection['A1']['threshold_ic'] == 0.1 and detection['A1']['p_fisher'] == pytest.approx(p_a1[0.1])
    assert detection['A3']['threshold_ic'] == 0.1
    assert detection['A2']['threshold_ic'] is None and detection['A4']['threshold_ic'] is None
    assert detection['A1']['rates'] == 'IC 0: 0/10; IC 0.05: 2/10; IC 0.1: 6/10'
    text = client.get('/results/planted').text
    assert 'A1: IC 0.1 (p = 0.005)' in text and 'A2: chưa xác định' in text
    reading = thesis.reading_detection(list(detection.values()))
    assert '2/4 tín hiệu có ngưỡng phát hiện' in reading and 'Đọc:' in reading


def test_near_table_has_wilson_bounds_and_p_against_ic_zero(client, results):
    rows = web_planted.near_rows_with_p(web_planted.near_rows(web_planted.read_summary(str(results / FOLDER))))
    a1 = {r['ic']: r for r in rows if r['a'] == 'A1'}
    assert (a1[0.1]['near_count'], a1[0.1]['n_runs']) == (6, 10) and a1[0.1]['rate'] == pytest.approx(0.6)
    assert (a1[0.1]['low'], a1[0.1]['high']) == st.wilson_interval(6, 10)
    assert a1[0.0]['p_fisher'] is None and a1[0.1]['p_fisher'] == pytest.approx(0.0054, abs=1e-4)
    assert all(r['n_runs'] == 10 for r in rows) and len(rows) == 12       # 4 A x 3 IC at the 100,000 budget
    text = client.get('/results/planted').text
    assert '6/10' in text and '0.60' in text and '0.31 – 0.83' in text
    assert 'A1 ở IC 0.1: 6/10' in text
    assert 'c-near-A1' in text and 'c-near-A4' in text and 'chart-data' in text


def test_near_chart_points_are_json_safe(results):
    chart = web_planted.near_chart(web_planted.near_rows(web_planted.read_summary(str(results / FOLDER))))
    assert set(chart) == {'A1', 'A2', 'A3', 'A4'} and [p[0] for p in chart['A1']] == [0.0, 0.05, 0.1]
    json.dumps(chart)


def test_planted_ignores_the_old_one_shot_folder(tmp_path):
    write_formulas(tmp_path)
    old = tmp_path / 'planted_window1'
    old.mkdir()
    pd.DataFrame([{'strength': 0.1, 'seed': 1, 'near': True, 'exact': True, 'oos_sharpe': 9.87}]).to_csv(old / 'runs.csv', index=False)
    (old / 'planted_formula.json').write_text('{"expression": "OLD_ONE_SHOT_FORMULA"}')
    text = TestClient(web_app.create_app(str(tmp_path))).get('/results/planted').text
    assert 'OLD_ONE_SHOT_FORMULA' not in text and '9.87' not in text and 'planted_window1' not in text


def test_illustration_picks_a_signal_and_reads_the_rq1_folder(client, results, monkeypatch):
    runs = pd.DataFrame([{'config': 'llm_mcts', 'ic': ic, 'formula': 'A1', 'seed': seed}
                         for ic in (0.0, 0.05) for seed in (1, 2)])
    runs.to_csv(results / FOLDER / 'runs.csv', index=False)
    rng = np.random.default_rng(0)
    index = pd.date_range('2020-01-01 09:00', periods=400, freq='1h')
    close = 1000.0 * np.cumprod(1.0 + rng.normal(0.0, 0.003, len(index)))
    base = pd.DataFrame({'Open': close, 'High': close * 1.002, 'Low': close * 0.998, 'Close': close,
                         'Volume': rng.uniform(1000, 5000, len(index))}, index=index)
    formula = mean_reversion_formula()
    seen_segments = []
    monkeypatch.setattr(planted_run, 'load_base', lambda segments: seen_segments.append(segments) or base)
    key = planted_run.calibration_key(base, 0.05, formula, TINY)
    (results / FOLDER / 'calibration.json').write_text(json.dumps({key: {'beta': 0.02}}))
    calls = []
    real_build = planted_run.build_planted_data

    def spy(base_frame, search_end, strength, seed, beta, formula_arg):
        calls.append((search_end, strength, seed, beta))
        return real_build(base_frame, search_end, strength, seed, beta, formula_arg)

    monkeypatch.setattr(planted_run, 'build_planted_data', spy)
    monkeypatch.setattr(web_app, '_planted_equity', lambda data, f, seed, mode: {
        'curve': pd.Series(np.linspace(1e9, 1.1e9, 20), index=data.evaluation.index[:20]),
        'z': 1.0, 'direction': 1.0, 'sharpe': 0.5, 'trades': 7})

    page = client.get('/results/planted/illustration?a=A2&strength=0.05&seed=2')
    assert page.status_code == 200 and seen_segments == [TINY]
    assert calls == [(TINY.search_end, 0.05, 2, 0.02), (TINY.search_end, 0.0, 2, 0.0)]
    assert 'c-equity' in page.text and 'c-prices' in page.text and thesis.ILLUSTRATION_TITLE in page.text
    assert 'Tín hiệu A2' in page.text

    (results / FOLDER / 'calibration.json').write_text('{}')      # not calibrated: a message, and nothing is written
    page = client.get('/results/planted/illustration?strength=0.05&seed=2')
    assert 'hiệu chỉnh' in page.text and 'c-prices' not in page.text
    assert (results / FOLDER / 'calibration.json').read_text() == '{}'


@pytest.mark.parametrize('query', ['?strength=0.03&seed=1', '?strength=0.05&seed=99', '?a=A9&strength=0.05&seed=1'])
def test_illustration_unknown_selection_gives_404(client, results, query):
    pd.DataFrame([{'config': 'llm_mcts', 'ic': 0.05, 'formula': 'A1', 'seed': 1}]).to_csv(results / FOLDER / 'runs.csv', index=False)
    assert client.get('/results/planted/illustration' + query).status_code == 404


def test_removed_routes_are_gone(client):
    for url in ('/planted', '/planted/planted_window1', '/api/planted/progress', '/api/planted/charts'):
        assert client.get(url).status_code == 404


# --------------------------------------------------------------------------- RQ1 chapter


def expected_primary(results):
    """The four primary p-values worked out directly from the fixture counts."""
    classical, odd = ('A1', 'A2'), ('A3', 'A4')
    rows = []
    for budget in (50_000, 100_000):
        for names in (classical, odd):
            def near(config):
                return sum(NEAR_100K[(config, a)][0.1] // (1 if budget == 100_000 else 2) for a in names)
            k1, k2 = near('llm_mcts'), near('mcts_only')
            rows.append(fisher_exact([[k1, 20 - k1], [k2, 20 - k2]], alternative='two-sided')[1])
    return rows, st.holm_adjust(rows)


def test_primary_tests_table_matches_independent_holm(client, results):
    p, holm = expected_primary(results)
    rows = web_rq1.read_primary(str(results / FOLDER))
    assert [(r['budget'], r['a_type']) for r in rows] == [(50_000, 'classical'), (50_000, 'odd'), (100_000, 'classical'),
                                                          (100_000, 'odd')]
    assert [r['p_two_sided'] for r in rows] == pytest.approx(p)
    assert [r['p_holm'] for r in rows] == pytest.approx(holm)
    assert rows[2]['near_llm_mcts'] == 7 and rows[2]['n_llm_mcts'] == 20 and rows[2]['near_mcts_only'] == 3
    text = client.get('/results/rq1').text
    for value in holm:
        assert f"{value:.3f}" in text
    assert 'Bảng 4.4' in text and '50.000 (trước phản hồi)' in text and '7/20' in text and '3/20' in text


def test_primary_reading_says_which_tests_pass_after_holm():
    base = {'a_type': 'classical', 'budget': 50_000, 'near_llm_mcts': 9, 'n_llm_mcts': 20, 'near_mcts_only': 2,
            'n_mcts_only': 20, 'p_two_sided': 0.01, 'p_holm': 0.04}
    none = [dict(base, p_holm=0.2), dict(base, a_type='odd', p_holm=0.5)]
    assert 'Không phép nào có p Holm < 0.05' in thesis.reading_primary(none)
    some = [base, dict(base, a_type='odd', near_llm_mcts=1, near_mcts_only=8, p_holm=0.03)]
    reading = thesis.reading_primary(some)
    assert '2/2 phép có p Holm < 0.05' in reading
    assert 'A kinh điển ở 50.000, LLM + MCTS cao hơn' in reading and 'A lạ ở 50.000, LLM + MCTS thấp hơn' in reading
    assert thesis.primary_value_rq1(some) == ('Lần chạy đầu: A kinh điển ở 50.000: p Holm = 0.040; '
                                              'A lạ ở 50.000: p Holm = 0.030')


def test_budget_series_has_wilson_bands_per_config_and_a(results):
    series = web_rq1.budget_series(web_planted.read_summary(str(results / FOLDER)))
    assert list(series) == ['A1', 'A2', 'A3', 'A4'] and list(series['A1']) == ['llm_mcts', 'mcts_only']
    points = series['A1']['llm_mcts']
    assert [p[0] for p in points] == [10_000.0, 50_000.0, 100_000.0]
    assert points[2][1] == pytest.approx(0.6) and (points[2][2], points[2][3]) == pytest.approx(st.wilson_interval(6, 10))
    assert points[1][1] == pytest.approx(0.3)         # 50,000: half of the last budget's count in the fixture
    assert web_rq1.budget_series(pd.DataFrame()) == {}
    reading = thesis.reading_budget(series, 0.1, 50_000)
    assert 'A1: LLM + MCTS 0.30 → 0.60' in reading and 'MCTS không LLM 0.10 → 0.20' in reading


def test_budget_figure_marks_the_end_of_phase_a(client):
    text = client.get('/results/rq1').text
    assert 'Hình 4.3' in text and 'c-budget-A1' in text and 'c-budget-A4' in text
    assert 'hết giai đoạn A, trước phản hồi' in text and '"mark": 50000' in text
    assert 'RQ1' in text


def test_coverage_table_reads_region_and_completions(client, results):
    rows = web_rq1.read_coverage(str(results / FOLDER))
    assert [(r['a'], r['in_region'], r['completions']) for r in rows] == [
        ('A1', False, None), ('A2', False, None), ('A3', False, None), ('A4', True, 10230692)]
    reading = thesis.reading_coverage(rows)
    assert '1/4 A nằm trong vùng' in reading and 'A4 qua `IndexArgmaxDiff`' in reading
    assert '10.230.692 cách điền' in reading and 'A1, A2, A3 nằm ngoài vùng' in reading
    text = client.get('/results/rq1').text
    assert 'Bảng 4.5' in text and '10.230.692' in text and 'ngoài' in text and 'trong' in text


def test_first_touch_table_keeps_touched_over_runs(client, results):
    rows = web_rq1.read_first_touch(str(results / FOLDER))
    cell = next(r for r in rows if (r['config'], r['a'], r['ic']) == ('llm_mcts', 'A1', 0.1))
    assert (cell['n_touched'], cell['n_runs']) == (6, 10)
    assert cell['median_iterations'] == pytest.approx(1750.0) and cell['median_wall_s'] == pytest.approx(35.0)   # seeds 1-6
    none = next(r for r in rows if (r['config'], r['a'], r['ic']) == ('mcts_only', 'A4', 0.1))
    assert none['n_touched'] == 0 and none['median_iterations'] is None
    assert [r['config'] for r in rows if r['a'] == 'A1' and r['ic'] == 0.1] == ['llm_mcts', 'mcts_only']
    reading = thesis.reading_touch(rows)
    assert 'A1: LLM + MCTS chạm 6/10, trung vị 1.750 vòng' in reading and 'MCTS không LLM chạm 0/10' in reading
    text = client.get('/results/rq1').text
    assert 'Bảng 4.6' in text and '6/10' in text


def test_walkforward_comparison_is_descriptive(client, results):
    rows = web_rq1.read_comparison(str(results))
    assert [r['config'] for r in rows] == ['mcts_only', 'buy_hold'] and rows[0]['ci_low'] == pytest.approx(-0.40)
    reading = thesis.reading_walkforward(rows)
    assert 'MCTS không LLM: chênh 0.50 (-0.40 đến 1.30, khoảng chứa 0, ρ = 0.55)' in reading
    assert 'Mua và giữ: chênh 1.00 (0.20 đến 1.90, khoảng không chứa 0, ρ = 0.10)' in reading
    text = client.get('/results/rq1').text
    assert 'Bảng 4.7' in text and '877' in text and '0.55' in text
    assert 'p Fisher' in text            # only the primary table carries p-values
    assert web_rq1.read_comparison(str(results / 'nowhere')) == []


def test_rq1_page_with_only_signals_and_coverage_shows_the_rest_pending(tmp_path):
    write_formulas(tmp_path)           # what the results folder holds before any search has run
    page = TestClient(web_app.create_app(str(tmp_path))).get('/results/rq1')
    text = page.text
    assert page.status_code == 200 and 'Traceback' not in text
    assert 'Bảng 4.5' in text and 'ts_mean(' in text and 'A4' in text         # coverage is filled
    assert text.count('main.py rq1 search') == 3 and 'main.py walkforward real' in text      # primary, figure, first touch
    assert 'Giá trị hiện tại: chưa có' in text.replace('</b>', '').replace('<b>', '')
    rows = {r['label']: r for r in thesis.progress_rows({'coverage': True, 'planted_formulas': True})}
    assert rows['Bảng 4.5']['status'] == 'done' and rows['Bảng 4.4']['status'] == 'none'


def test_rq1_page_without_any_file_is_pending(tmp_path):
    text = TestClient(web_app.create_app(str(tmp_path))).get('/results/rq1').text
    assert text.count('chưa có') >= 5 and 'Traceback' not in text


# --------------------------------------------------------------------------- supplementary run

# Near counts of the supplementary fixture out of 40 seeds per (configuration, A, IC) at the last budget.
SUPPLEMENT_NEAR = {
    ('llm_mcts', 'A1'): {0.0: 0, 0.1: 6}, ('llm_mcts', 'A2'): {0.0: 0, 0.1: 13},
    ('mcts_only', 'A1'): {0.0: 0, 0.1: 0}, ('mcts_only', 'A2'): {0.0: 2, 0.1: 4},
}


def write_supplement(root, near_last=SUPPLEMENT_NEAR):
    folder = root / web_planted.SUPPLEMENT_PLANTED_DIR
    folder.mkdir(parents=True, exist_ok=True)
    checkpoints = checkpoint_frame(near_last, seeds=40)
    rq.summarize_checkpoints(checkpoints).to_csv(folder / 'summary.csv', index=False)
    rq.primary_tests(checkpoints).to_csv(folder / 'primary_tests.csv', index=False)
    return folder


def supplement_table(text):
    start = text.index('<b>Bảng 4.9')
    return text[start:text.index('</table>', start)]


def table_rows(table):
    import re
    return [re.findall(r'<td[^>]*>(.*?)</td>', row, flags=re.S) for row in re.findall(r'<tr><td.*?</tr>', table, flags=re.S)]


def test_supplement_table_has_the_three_preset_tests_from_independent_counts(results):
    write_supplement(results)
    client = TestClient(web_app.create_app(str(results)))
    text = client.get('/results/rq1').text
    assert text.index('<b>Bảng 4.4') < text.index('<b>Bảng 4.9') < text.index('Hình 4.3 —')
    rows = table_rows(supplement_table(text))
    assert [r[0] for r in rows] == ['RQ1a', 'RQ2b', 'RQ2b']
    pooled = fisher_exact([[19, 61], [4, 76]], alternative='two-sided')[1]
    a1 = fisher_exact([[6, 34], [0, 40]], alternative='greater')[1]
    a2 = fisher_exact([[13, 27], [0, 40]], alternative='greater')[1]
    assert a2 < 0.0005 and a1 < 0.05
    bounds = ['{:.2f} – {:.2f}'.format(*st.wilson_interval(k, n)) for k, n in ((19, 80), (4, 80))]
    assert rows[0][2:] == [f'19/80 ({bounds[0]})', f'4/80 ({bounds[1]})', f'{pooled:.2g}', '—']
    assert [rows[1][2].split()[0], rows[1][3].split()[0]] == ['6/40', '0/40']
    assert rows[1][4:] == [f'{a1:.2g}', f'{a1:.2g}']
    assert [rows[2][2].split()[0], rows[2][3].split()[0]] == ['13/40', '0/40']
    assert rows[2][4:] == ['&lt; 0.001', '&lt; 0.001']           # Holm of the smaller p: 2 x a2, still below 0.001
    result = web_rq1.read_supplement(str(results / web_planted.SUPPLEMENT_PLANTED_DIR))
    assert [t['p_holm'] for t in result['rq2b']] == pytest.approx([a1, 2 * a2])
    assert 'LLM + MCTS tìm lại gần nhiều hơn MCTS không LLM (19/80 so với 4/80' in text
    assert 'A1 tìm lại được' in text and 'không gộp với Bảng 4.4' in text
    assert '7/20' in text                                         # the first run's table is unchanged
    overview = client.get('/').text
    row = overview[overview.index('Bảng 4.9'):]
    assert '✅ Xong' in row[:row.index('</tr>')]


def test_supplement_table_leaves_out_the_other_budget_and_the_stored_holm(results):
    folder = write_supplement(results)
    frame = pd.read_csv(folder / 'primary_tests.csv')
    at_50k = (frame['budget'] == 50_000) & (frame['a_type'] == 'classical')
    frame.loc[at_50k, ['near_llm_mcts', 'near_mcts_only', 'p_two_sided']] = [33, 1, 0.0777]
    frame.loc[frame['a_type'] == 'classical', 'p_holm'] = 0.0888
    frame.to_csv(folder / 'primary_tests.csv', index=False)
    text = TestClient(web_app.create_app(str(results))).get('/results/rq1').text
    table = supplement_table(text)
    for hidden in ('33/80', '0.078', '0.089', '50.000'):
        assert hidden not in table
    assert '19/80' in table


def test_supplement_sentences_adapt_when_nothing_passes(results):
    write_supplement(results, {key: {0.0: 0, 0.1: 2} for key in SUPPLEMENT_NEAR})
    result = web_rq1.read_supplement(str(results / web_planted.SUPPLEMENT_PLANTED_DIR))
    reading = thesis.reading_supplement(result)
    assert 'không phân biệt được LLM + MCTS với MCTS không LLM (4/80 so với 4/80, p = 1)' in reading
    assert 'nhiều hơn' not in reading and 'A1 chưa tách khỏi IC 0' in reading
    assert 'tìm lại được' not in thesis.planted_supplement_note(result)


def test_planted_page_adds_the_supplement_sentence_with_a_link(results):
    write_supplement(results)
    text = TestClient(web_app.create_app(str(results))).get('/results/planted').text
    start = text.index('Chạy bổ sung trên seed mới')
    assert text.index('<b>Bảng 4.2') < start < text.index('<b>Bảng 4.3')
    sentence = text[start:text.index('</p>', start)]
    assert 'A1 tìm lại được (6/40 so với 0/40, p Holm = 0.013)' in sentence
    assert 'A2 tìm lại được (13/40 so với 0/40, p Holm &lt; 0.001)' in sentence
    assert 'href="/results/rq1"' in sentence


def cut_summary(folder):
    lines = (folder / 'summary.csv').read_text().splitlines(True)
    at = next(i for i, line in enumerate(lines) if line.startswith('llm_mcts,0.1,A2,100000,'))
    (folder / 'summary.csv').write_text(''.join(lines[:at]) + 'llm_mcts,0.1,A2,100000,40')


def cut_primary(folder):
    text = (folder / 'primary_tests.csv').read_text()
    at = text.index('100000,classical,0.1,') + len('100000,classical,0.1,19')
    (folder / 'primary_tests.csv').write_text(text[:at])


@pytest.mark.parametrize('damage', [
    lambda folder: (folder / 'summary.csv').unlink(), lambda folder: (folder / 'primary_tests.csv').unlink(),
    lambda folder: (folder / 'summary.csv').write_text(''), cut_summary, cut_primary],
    ids=['no-summary', 'no-primary', 'empty-summary', 'cut-summary', 'cut-primary'])
def test_supplement_with_missing_or_half_written_files_is_pending(results, damage):
    damage(write_supplement(results))
    client = TestClient(web_app.create_app(str(results)))
    page = client.get('/results/rq1')
    assert page.status_code == 200 and '<b>Bảng 4.9' in page.text
    assert thesis.RQ1_SUPPLEMENT_PENDING.split('`')[0] in page.text and '19/80' not in page.text
    planted_page = client.get('/results/planted')
    assert planted_page.status_code == 200 and 'Chạy bổ sung' not in planted_page.text
    overview = client.get('/').text
    row = overview[overview.index('Bảng 4.9'):]
    assert 'Chưa có kết quả' in row[:row.index('</tr>')]


# --------------------------------------------------------------------------- placebo chapter


def write_walkforward(root, with_real=False, folder='llm_mcts'):
    path = root / 'walkforward' / folder
    path.mkdir(parents=True)
    sharpes = [-0.5, 0.0, 0.2, 1.0]
    rows = [{'mode': 'placebo', 'placebo_set': i + 1, 'n_days': 877, 'n_windows': 7, 'sharpe': v, 'p_value': np.nan}
            for i, v in enumerate(sharpes)]
    if with_real:
        rows.append({'mode': 'real_seed1', 'placebo_set': 0, 'n_days': 877, 'n_windows': 7, 'sharpe': 0.5, 'p_value': np.nan})
        rows.append({'mode': 'real_mean', 'placebo_set': 0, 'n_days': 877, 'n_windows': 7, 'sharpe': 1.5, 'p_value': np.nan})
    pd.DataFrame(rows).to_csv(path / 'summary.csv', index=False)


def test_placebo_page_shows_distribution_and_pending_p(tmp_path):
    write_walkforward(tmp_path)
    text = TestClient(web_app.create_app(str(tmp_path))).get('/results/placebo').text
    assert 'chờ lần chạy thật' in text and 'nan' not in text.lower().replace('nhận', '')
    assert 'lớn nhất 1.00' in text and 'phải lớn hơn 1.00' in text and 'p = 0.20' in text  # 1 / (K + 1), K = 4
    assert text.count('<tr><td>') == 4


def test_placebo_reads_only_the_new_system_folder(tmp_path):
    write_walkforward(tmp_path, folder='oneshot_placebo')            # the old one-shot placebo
    text = TestClient(web_app.create_app(str(tmp_path))).get('/results/placebo').text
    assert 'Sharpe trung bình' not in text and text.count('<tr><td>') == 0 and 'chart-data">null' in text.replace(' ', '')
    assert 'Giá trị hiện tại: chưa có' in text.replace('</b>', '').replace('<b>', '') and 'cần `main.py walkforward placebo`' in text.replace('&#96;', '`')


def test_placebo_p_counts_sets_at_least_as_good_as_real(tmp_path):
    write_walkforward(tmp_path, with_real=True)
    view = web_app.placebo.placebo_view(web_app.placebo.read_summary(str(tmp_path / 'walkforward' / 'llm_mcts')))
    assert view['p'] == pytest.approx(2 / 5)  # real 0.5: only the 1.0 set is at least as good
    assert view['mean'] == pytest.approx(0.175) and view['max'] == 1.0
    text = thesis.reading_placebo(view)
    assert 'p = 0.400' in text and 'seed 1' in text and 'chỉ để mô tả' in text
    assert view['real'] == 0.5 and view['real_mean'] == 1.5   # p and the marker use seed 1, not the mean
    chart = web_app.placebo.chart_points(view)
    assert chart['real'] == 0.5


def test_placebo_page_marks_seed_one_sharpe_as_real(tmp_path):
    write_walkforward(tmp_path, with_real=True)
    text = TestClient(web_app.create_app(str(tmp_path))).get('/results/placebo').text
    assert 'p = 0.400' in text and '"real": 0.5' in text.replace('"real":0.5', '"real": 0.5') and '1.5' in text


def test_placebo_p_counts_a_tie_as_at_least_as_good():
    summary = pd.DataFrame({'mode': ['placebo', 'placebo', 'real_seed1'], 'placebo_set': [1, 2, 0], 'sharpe': [0.5, 0.1, 0.5]})
    assert web_app.placebo.placebo_view(summary)['p'] == pytest.approx(2 / 3)


def test_placebo_page_without_files_says_missing(tmp_path):
    text = TestClient(web_app.create_app(str(tmp_path))).get('/results/placebo').text
    assert 'chưa có' in text and 'Giá trị hiện tại' in text


def write_real_returns(folder, returns):
    folder.mkdir(parents=True, exist_ok=True)
    days = pd.date_range('2022-07-01', periods=len(next(iter(returns.values()))))
    rows = [{'date': date, 'window': i // 2 + 1, 'seed': seed, 'mode': 'real', 'placebo_set': 0, 'return': value}
            for seed, values in returns.items() for i, (date, value) in enumerate(zip(days, values))]
    rows.append(dict(rows[0], mode='placebo', placebo_set=1, **{'return': 99.0}))
    path = folder / 'returns.csv'
    pd.DataFrame(rows[::-1]).to_csv(path, index=False)
    return path


def test_walkforward_reader_uses_seed_sharpes_and_additive_equity(tmp_path):
    folder = tmp_path / 'walkforward'
    ref_path = write_real_returns(folder / 'llm_mcts', {1: [.12, .04, -.06, .02], 2: [0, -.04, -.10, .06]})
    other_path = write_real_returns(folder / 'mcts_only', {1: [.02, -.02, 0, -.04], 2: [.06, .02, .04, -.08]})
    ref, other = [web_walkforward.config_result(web_walkforward.read_returns(path)) for path in (ref_path, other_path)]
    annual = np.sqrt(252)

    assert ref['window_sharpes'] == pytest.approx({1: 0.5 * annual, 2: -0.375 * annual})
    assert ref['mean_returns'].tolist() == pytest.approx([.06, 0, -.08, .04])
    assert ref['curve'].tolist() == pytest.approx([1.06, 1.06, .98, 1.02])
    assert ref['sharpe'] == pytest.approx(.005 / np.sqrt(.002875) * annual)
    assert ref['max_drawdown'] == pytest.approx(-8)
    assert other['window_sharpes'] == pytest.approx({1: annual, 2: -2 * annual / 3})
    assert other['mean_returns'].tolist() == pytest.approx([.04, 0, .02, -.06])
    assert other['curve'].tolist() == pytest.approx([1.04, 1.04, 1.06, 1.00])
    assert other['sharpe'] == pytest.approx(0)
    assert other['max_drawdown'] == pytest.approx(-6)


@pytest.fixture
def real_walkforward(tmp_path):
    for config in ('llm_mcts', 'mcts_only', 'random', 'llm_only', 'tsmom', 'buy_hold'):
        seeds = (1,) if config in ('llm_only', 'tsmom', 'buy_hold') else range(1, 6)
        write_real_returns(tmp_path / 'walkforward' / config,
                           {seed: ([.03, -.01] if seed == 1 else [.01, -.02]) * 7 for seed in seeds})
    return tmp_path


def test_walkforward_page_renders_frozen_results_and_progress(real_walkforward):
    import re

    client = TestClient(web_app.create_app(str(real_walkforward)))
    page = client.get('/results/walkforward')
    assert page.status_code == 200
    assert 'LLM + MCTS seed 1 = 7.94' in page.text and 'Chuỗi trung bình 5 seed = -1.98' in page.text
    assert 'qua 7 cửa sổ với 14 ngày ngoài mẫu' in page.text
    assert 'Hình 4.4' in page.text and 'Bảng 4.8' in page.text and 'main.py walkforward real' not in page.text
    assert all(f'href="{path}"' in page.text.split('<main>')[1] for path in ('/results/placebo', '/results/rq1'))
    payload = re.search(r'id="chart-data">([^<]+)</script>', page.text).group(1)
    chart = json.loads(payload)
    assert len(chart['labels']) == 14
    assert [m['index'] for m in chart['markers']] == [2, 4, 6, 8, 10, 12]
    assert [s['label'].split(' (Sharpe')[0] for s in chart['series']] == [
        'LLM + MCTS seed 1', 'LLM + MCTS trung bình 5 seed', 'MCTS không LLM trung bình 5 seed',
        'Tìm ngẫu nhiên trung bình 5 seed', 'LLM không tìm', 'TSMOM', 'Mua và giữ']
    assert chart['series'][0]['values'][:3] == pytest.approx([1.03, 1.02, 1.05])
    overview = client.get('/').text
    for label in ('Chương 4.4', 'Bảng 4.8', 'Hình 4.4'):
        assert '✅ Xong' in overview.split(label, 1)[1].split('</tr>', 1)[0]


def test_walkforward_page_is_pending_without_folder_or_file(tmp_path, real_walkforward):
    (real_walkforward / 'walkforward' / 'random' / 'returns.csv').unlink()
    for root in (tmp_path / 'missing', real_walkforward):
        page = TestClient(web_app.create_app(str(root))).get('/results/walkforward')
        assert page.status_code == 200
        assert 'Chưa có kết quả.' in page.text and 'id="c-walkforward"' not in page.text
        assert 'main.py walkforward real' in page.text and 'main.py walkforward summary' in page.text


def test_walkforward_never_reads_supplementary_folder(real_walkforward, monkeypatch):
    write_real_returns(real_walkforward / 'walkforward_gpt41' / 'llm_mcts', {1: [.08, .10] * 7})
    reads = []
    read_csv = pd.read_csv

    def record_read(path, *args, **kwargs):
        reads.append(path)
        return read_csv(path, *args, **kwargs)

    monkeypatch.setattr(pd, 'read_csv', record_read)
    page = TestClient(web_app.create_app(str(real_walkforward))).get('/results/walkforward')
    assert page.status_code == 200 and 'id="c-walkforward"' in page.text
    assert reads == [real_walkforward / 'walkforward' / config / 'returns.csv' for config in web_walkforward.CONFIGS]


def test_system_api_survives_failing_nvidia_smi(client, monkeypatch):
    def broken(*args, **kwargs):
        raise FileNotFoundError('nvidia-smi')
    monkeypatch.setattr(web_system.subprocess, 'run', broken)
    data = client.get('/api/system').json()
    assert {'cpu_percent', 'cpu_per_core', 'ram', 'gpu', 'gpu_error', 'disk'} <= set(data)
    assert data['gpu'] is None and 'FileNotFoundError' in data['gpu_error']
    assert 0.0 <= data['ram']['percent'] <= 100.0 and data['disk']['free_gb'] > 0
    assert client.get('/system').status_code == 200


# --------------------------------------------------------------------------- method chapter


def test_method_page_lists_every_node_and_windows(tmp_path):
    from strategy_workflows.WalkForward import WINDOWS
    from web import pipeline
    html = TestClient(web_app.create_app(tmp_path)).get('/method').text
    for node in pipeline.NODES:
        assert f'id="node-{node["id"]}"' in html
        assert node['label'].split()[0] in html
    for window in WINDOWS:
        assert window.eval_end in html and window.train_end in html
    assert 'chưa có' in html  # no blueprint set in the temp root
    for question in pipeline.THESIS['rqs']:
        assert f'data-nodes="{" ".join(question["nodes"])}"' in html


def test_blueprint_summary_counts_completions_operators_and_space(tmp_path):
    write_blueprint_set(tmp_path)
    summary = web_method.blueprint_summary(str(tmp_path))
    compiler = SemanticCompiler()
    expected = [count_completions(compiler.compile_blueprint(b['macro_blueprint'])) for b in BLUEPRINTS]
    assert [b['completions'] for b in summary['blueprints']] == expected
    assert summary['count'] == 2 and summary['set_size'] == sum(expected)
    assert summary['grammar_size'] == count_grammar() and summary['set_size'] < summary['grammar_size']
    assert summary['operators_used'] == 6 and summary['operators_total'] == 19      # not_, greater_than, ts_max, ts_mean, sub, ts_min
    assert summary['operators_missing'] and 'ts_min' not in summary['operators_missing']
    assert summary['roots'] == [('not_', 1), ('sub', 1)]
    assert web_method.blueprint_summary(str(tmp_path / 'nowhere')) is None


def test_blueprint_with_a_compile_error_does_not_break_the_page(tmp_path):
    path = tmp_path / web_method.BLUEPRINT_SET
    path.parent.mkdir(parents=True)
    path.write_text(json.dumps([BLUEPRINTS[0], {'name': 'Broken', 'macro_blueprint': 'nonsense(?)'}]))
    summary = web_method.blueprint_summary(str(tmp_path))
    assert summary['blueprints'][1]['completions'] is None and summary['set_size'] == summary['blueprints'][0]['completions']
    assert TestClient(web_app.create_app(str(tmp_path))).get('/method').status_code == 200


def test_method_page_shows_set_configs_feedback_and_space_sizes(client):
    html = client.get('/method').text
    for label in ('Bảng 3.1', 'Bảng 3.2', 'Bảng 3.3', 'Bảng 3.4'):
        assert label in html
    summary = web_method.blueprint_summary(str(client.app.state.results_root))
    assert thesis.sci(count_grammar()) in html and thesis.sci(summary['set_size']) in html
    assert f"{summary['operators_used']}/19 toán tử" in html
    for key in ('llm_mcts', 'mcts_only', 'random', 'llm_only', 'buy_hold, tsmom'):
        assert key in html
    plan = BudgetPlan()
    assert 'Giai đoạn A' in html and 'Phản hồi' in html and 'Giai đoạn B' in html and 'Mốc ngân sách' in html
    assert thesis.num(plan.phase_a) in html and thesis.num(plan.total - plan.phase_a) in html


def test_sci_formats_big_integers():
    assert thesis.sci(190409733055739261518522637957499753133894) == '1.9 × 10⁴¹'
    assert thesis.sci(221280682387022) == '2.2 × 10¹⁴' and thesis.sci(10230692) == '1.0 × 10⁷'
    assert thesis.num(100000) == '100.000'


def test_feedback_steps_follow_the_budget_plan():
    plan = BudgetPlan(total=1000, phase_a=400, feedback_blueprints=3, feedback_expressions=4, checkpoints=(400, 1000))
    steps = {s['stage']: s['text'] for s in thesis.feedback_steps(plan, 8)}
    assert '8 blueprint' in steps['Giai đoạn A'] and 'mỗi blueprint 50 vòng' in steps['Giai đoạn A']
    assert '4 biểu thức' in steps['Phản hồi'] and '3 blueprint mới' in steps['Phản hồi']
    assert '600 vòng còn lại' in steps['Giai đoạn B'] and '400, 1.000 vòng' in steps['Mốc ngân sách']
    assert 'Các blueprint' in thesis.feedback_steps(plan, None)[0]['text']


def test_blueprint_summary_reads_roots_only_from_the_rq1_set():
    assert '20261031_rq1' in web_method.BLUEPRINT_SET and '20261029' not in web_method.BLUEPRINT_SET


def test_overview_has_thesis_header_and_progress(client):
    from web import pipeline
    html = client.get('/').text
    assert pipeline.THESIS['title'] in html and pipeline.THESIS['title_vi'] in html
    for question in pipeline.THESIS['rqs']:
        assert question['id'] in html
    for item in thesis.ITEMS:
        assert item['label'] in html


def test_progress_status_follows_availability():
    rows = {r['label']: r for r in thesis.progress_rows({'planted_formulas': True, 'planted_detection': True})}
    assert rows['Bảng 4.1']['status'] == 'done' and rows['Bảng 4.2']['status'] == 'done' and rows['Bảng 4.3']['status'] == 'none'
    rows = {r['label']: r for r in thesis.progress_rows({})}
    assert rows['Bảng 4.1']['status'] == 'none' and rows['Hình 4.2']['status'] == 'none' and rows['Bảng 4.4']['status'] == 'none'


def test_item_labels_are_unique_and_every_item_names_its_rq_or_none():
    labels = [i['label'] for i in thesis.ITEMS]
    assert len(labels) == len(set(labels))
    for item in thesis.ITEMS:
        if item['chapter'].startswith('/results'):
            assert item['rq'] in ('RQ1', 'RQ2', 'RQ1, RQ2')
            assert item.get('role', 'chính') in thesis.ROLE_HELP


def test_overview_progress_follows_the_real_files(client):
    html = client.get('/').text
    text = html[html.index('Tiến độ luận văn'):]
    for label in ('Bảng 4.1', 'Bảng 4.2', 'Bảng 4.3', 'Hình 4.1', 'Bảng 4.4', 'Hình 4.3', 'Bảng 4.5', 'Bảng 4.6',
                  'Bảng 4.7', 'Bảng 3.1'):
        row = text[text.index(label):]
        assert '✅ Xong' in row[:row.index('</tr>')], label
    row = text[text.index('Hình 4.2'):]
    assert 'Chưa có kết quả' in row[:row.index('</tr>')]          # no placebo in the fixture


def test_nav_follows_chapter_order(client):
    html = client.get('/').text
    order = ['href="/"', 'href="/data"', 'href="/method"', 'href="/results/planted"', 'href="/results/placebo"',
             'href="/results/rq1"', 'href="/results/walkforward"', 'Công cụ (ngoài luận văn)', 'href="/system"']
    positions = [html.index(o) for o in order]
    assert positions == sorted(positions)


def test_web_does_not_reference_docs():
    from pathlib import Path
    for path in Path(web_app.__file__).parent.rglob('*'):
        if path.suffix in ('.py', '.html'):
            assert 'docs/' not in path.read_text(encoding='utf-8'), path.name


def test_pipeline_data_is_consistent():
    from web import pipeline
    ids = [n['id'] for n in pipeline.NODES]
    assert len(ids) == len(set(ids))
    group_ids = {g['id'] for g in pipeline.GROUPS}
    for node in pipeline.NODES:
        assert node['status'] in pipeline.STATUSES
        assert node['group'] in group_ids
    for edge in pipeline.EDGES:
        assert edge['from'] in ids and edge['to'] in ids
    for question in pipeline.THESIS['rqs']:
        assert set(question['nodes']) <= set(ids)
    text = ' '.join(' '.join(n['details']) + n.get('note', '') for n in pipeline.NODES)
    for old in ('planted_window1', 'oneshot', 'ngữ pháp cũ', '20261029'):
        assert old not in text


def test_method_page_draws_walkforward_timeline(tmp_path):
    from strategy_workflows.WalkForward import WINDOWS
    html = TestClient(web_app.create_app(tmp_path)).get('/method').text
    svg = html[html.index('<svg class="gantt"'):html.index('</svg>', html.index('<svg class="gantt"'))]
    for kind in ('train', 'validation', 'eval'):
        assert svg.count(f'class="bar-{kind}"') == 7
    first = WINDOWS[0]
    assert f'{first.search_start} → {first.train_end}' in svg and f'{first.eval_start} → {first.eval_end}' in svg
    assert 'Hình 3.2' in html and 'Bảng 3.1' in html


# --------------------------------------------------------------------------- metric roles


def test_glossary_covers_every_metric_column_shown():
    import re
    from pathlib import Path
    templates = Path(web_app.__file__).parent / 'templates'
    used = set()
    for path in templates.glob('*.html'):
        used |= set(re.findall(r'metric\.(\w+)\.measures', path.read_text(encoding='utf-8')))
    assert used and used <= set(thesis.METRICS)
    for entry in thesis.METRICS.values():
        assert entry['name'] and entry['measures'] and entry['reading'] and entry['role'] in thesis.ROLE_HELP
    for keys in (thesis.PLANTED_METRICS, thesis.RQ1_METRICS, thesis.PLACEBO_METRICS, thesis.WF_METRICS):
        assert set(keys) <= set(thesis.METRICS)
    assert thesis.PLANTED_PRIMARY in thesis.PLANTED_METRICS and thesis.RQ1_PRIMARY in thesis.RQ1_METRICS
    assert thesis.WF_PRIMARY in thesis.WF_METRICS


@pytest.mark.parametrize('url', CHAPTER_PAGES)
def test_chapter_pages_open_with_primary_metric_box(client, url):
    text = client.get(url).text
    assert 'Chỉ số chính' in text and 'Giá trị hiện tại' in text and 'Chỉ số dùng trong chương này' in text
    assert text.index('Chỉ số chính') < text.index('Chỉ số dùng trong chương này')


@pytest.mark.parametrize('url', CHAPTER_PAGES)
def test_metric_list_rendered_once(client, url):
    assert client.get(url).text.count('Chỉ số dùng trong chương này') == 1


def test_primary_metrics_and_roles_of_the_new_chapters(client):
    planted_text = client.get('/results/planted').text
    assert 'A1: IC 0.1 (p = 0.005)' in planted_text            # primary value: the thresholds, from the data
    rq1_text = client.get('/results/rq1').text
    assert 'role-chính' in rq1_text and 'role-chẩn-đoán' in rq1_text and 'role-phụ' in rq1_text
    assert 'p Holm = ' in rq1_text
    rows = {r['label']: r for r in thesis.progress_rows({})}
    assert rows['Bảng 4.2']['role'] == 'chính' and rows['Bảng 4.3']['role'] == 'phụ'
    assert rows['Bảng 4.4']['role'] == 'chính' and rows['Bảng 4.5']['role'] == 'chẩn đoán'
    roles = {m['key']: m['role'] for m in thesis.metric_rows(thesis.RQ1_METRICS, thesis.RQ1_ROLE_OVERRIDES)}
    assert roles['holm_p'] == 'chính' and roles['wf_sharpe'] == 'phụ'


def test_glossary_states_near_threshold_and_placebo_tag():
    from strategy_workflows.PlantedSignal import NEAR_CORRELATION
    assert f'{NEAR_CORRELATION:g}' in thesis.METRICS['near']['measures']
    assert thesis.ITEM_BY_KEY['placebo_dist']['role'] == 'chính'


# --------------------------------------------------------------------------- derived diagram statuses, seeds, feedback health


def node_status(html, node_id):
    """Status class (st-done / st-progress / st-todo ...) of one diagram node in the rendered method page."""
    start = html.index(f'id="node-{node_id}"')
    return html[html.rindex('class="node ', 0, start):start].split('st-')[1].split('"')[0].split()[0]


def write_walkforward_real(root):
    path = root / 'walkforward' / 'llm_mcts' / 'summary.csv'
    frame = pd.read_csv(path)
    frame.loc[len(frame)] = {'mode': 'real_seed1', 'placebo_set': 0, 'n_days': 877, 'n_windows': 7, 'sharpe': 0.5,
                             'p_value': np.nan}
    frame.to_csv(path, index=False)


def test_diagram_statuses_follow_the_result_files(tmp_path):
    from web import pipeline
    nothing = pipeline.derived_states({})
    assert {k: nothing[k]['status'] for k in pipeline.COMPARISON_NODES} == {
        'rq2_planted': 'todo', 'rq1': 'todo', 'rq2_placebo': 'todo'}
    planted_only = pipeline.derived_states({'planted_detection': True, 'rq1_primary': True})
    assert planted_only['rq2_planted']['status'] == 'done' and planted_only['rq1']['status'] == 'progress'
    with_walkforward = pipeline.derived_states({'rq1_primary': True, 'wf_comparison': True})
    assert with_walkforward['rq1']['status'] == 'done'
    sets_only = pipeline.derived_states({'placebo_runs': True})
    assert sets_only['rq2_placebo']['status'] == 'progress' and 'chờ lần chạy thật' in sets_only['rq2_placebo']['note']
    assert pipeline.derived_states({'placebo_runs': True, 'placebo_real': True})['rq2_placebo']['status'] == 'done'

    write_rq1(tmp_path)                                  # planted benchmark and primary tests, no comparison, no placebo
    html = TestClient(web_app.create_app(str(tmp_path))).get('/method').text
    assert node_status(html, 'rq2_planted') == 'done' and node_status(html, 'rq1') == 'progress'
    assert node_status(html, 'rq2_placebo') == 'todo'
    write_comparison(tmp_path)
    write_walkforward(tmp_path)
    html = TestClient(web_app.create_app(str(tmp_path))).get('/method').text
    assert node_status(html, 'rq1') == 'done' and node_status(html, 'rq2_placebo') == 'progress'
    write_walkforward_real(tmp_path)
    html = TestClient(web_app.create_app(str(tmp_path))).get('/method').text
    assert node_status(html, 'rq2_placebo') == 'done'


def method_node(html, node_id):
    """(status class, note) of one diagram node: the class from the drawing, the note from its detail card."""
    import re
    card = html[html.index(f'<div id="info-{node_id}"'):]
    note = re.search(r'<span class="muted small">(.*?)</span>', card[:card.index('</h2>')])
    return node_status(html, node_id), note.group(1) if note else ''


FROZEN = {'git_commit': 'abcdef0123456789', 'reward_mode': 'sharpe'}


@pytest.mark.parametrize('content, status, note, blueprint_note', [
    (json.dumps(FROZEN), 'done', 'đã đóng băng, commit abcdef0', 'bộ 20 blueprint, đã đóng băng'),
    ('{}', 'done', 'đã đóng băng', 'bộ 20 blueprint, đã đóng băng'),
    (None, 'todo', '', 'bộ 20 blueprint, chờ đóng băng'),
    ('{"git_commit": "abc', 'todo', '', 'bộ 20 blueprint, chờ đóng băng'),
    ('[1, 2]', 'todo', '', 'bộ 20 blueprint, chờ đóng băng'),
], ids=['present', 'no-commit', 'missing', 'broken', 'not-an-object'])
def test_freeze_node_follows_frozen_json(tmp_path, content, status, note, blueprint_note):
    (tmp_path / 'walkforward').mkdir()
    if content is not None:
        (tmp_path / 'walkforward' / 'frozen.json').write_text(content)
    html = TestClient(web_app.create_app(str(tmp_path))).get('/method').text
    assert method_node(html, 'freeze') == (status, note)
    assert method_node(html, 'blueprints') == ('done', blueprint_note)


def test_oos_and_search_nodes_wait_for_the_real_run(tmp_path):
    html = TestClient(web_app.create_app(str(tmp_path))).get('/method').text
    assert method_node(html, 'oos') == ('todo', '')
    for node in ('mcts_a', 'feedback', 'mcts_b', 'trade'):
        assert method_node(html, node) == ('done', 'mã xong')


def test_oos_node_counts_the_days_of_the_real_run(real_walkforward):
    html = TestClient(web_app.create_app(str(real_walkforward))).get('/method').text
    days = len(web_walkforward.read_results(str(real_walkforward))['seed1_curve'])
    assert method_node(html, 'oos') == ('done', f'đã chạy đúng một lần, {thesis.num(days)} ngày')
    for node in ('mcts_a', 'feedback', 'mcts_b', 'trade'):
        assert method_node(html, node) == ('done', 'đã chạy trên dữ liệu thật')


def test_with_every_result_present_only_the_hmm_node_is_not_done():
    from web import pipeline

    class Everything(dict):
        def get(self, key, default=None):
            return True

    view = pipeline.build_view(Everything(), {'frozen_commit': 'abcdef0123', 'oos_days': 877})
    assert [n['id'] for n in view['nodes'] if n['status'] != 'done'] == ['hmm']
    assert not [n['id'] for n in view['nodes'] if 'chờ' in n.get('note', '')]


def test_diagram_reward_and_benchmark_details_match_the_runs():
    from web import pipeline
    details = {n['id']: ' '.join(n['details']) for n in pipeline.NODES}
    assert 'tương quan lớn nhất' not in details['mcts_a'] and 'dưới 15 giao dịch' in details['mcts_a']
    assert 'như cửa sổ 1' not in details['rq2_planted']
    segments = Segments()
    for bound in (segments.train_end, segments.search_end, segments.eval_end):
        assert bound in details['rq2_planted']
    assert 'Bảng 4.9' in details['rq2_planted']
    rows = {r['label']: r for r in thesis.progress_rows({})}
    assert rows['Chương 3']['status'] == 'done'


def test_primary_boxes_name_the_first_run_and_add_the_supplement(results):
    client = TestClient(web_app.create_app(str(results)))
    for url in ('/results/planted', '/results/rq1'):
        text = client.get(url).text
        assert 'Lần chạy đầu: ' in text and 'Chạy bổ sung (Bảng 4.9)' not in text
    write_supplement(results)
    planted_text = client.get('/results/planted').text
    assert ('Chạy bổ sung (Bảng 4.9): ở IC 0.1, A1 tìm lại được (p Holm = 0.013); '
            'A2 tìm lại được (p Holm &lt; 0.001).') in planted_text
    assert ('Chạy bổ sung (Bảng 4.9): ở IC 0.1, LLM + MCTS tìm lại gần nhiều hơn MCTS không LLM '
            '(19/80 so với 4/80, p = 0.0012).') in client.get('/results/rq1').text


def test_diagram_draws_the_feedback_round_and_the_rq1_edge():
    from web import pipeline
    ids = {n['id'] for n in pipeline.NODES}
    assert {'mcts_a', 'feedback', 'mcts_b'} <= ids and 'mcts' not in ids
    edges = {(e['from'], e['to']) for e in pipeline.EDGES}
    assert {('mcts_a', 'feedback'), ('feedback', 'mcts_b'), ('mcts_b', 'top100')} <= edges
    assert ('rq2_planted', 'rq1') in edges and ('oos', 'rq1') in edges
    loop = [e for e in pipeline.EDGES if e.get('loop')]
    assert len(loop) == 1 and (loop[0]['from'], loop[0]['to']) == ('trade', 'mcts_a')
    by_id = {n['id']: n for n in pipeline.NODES}
    assert 'RQ1' in by_id['rq2_planted']['label'] and 'RQ2' in by_id['rq2_planted']['label']
    text = ' '.join(' '.join(by_id[i]['details']) for i in ('feedback', 'mcts_a', 'blueprints'))
    assert thesis.num(BudgetPlan().phase_a) in text and thesis.num(16384) in text and 'IC lấy trên z-score' in text
    assert 'BlueprintGeneration.py' in text and 'GenerateStrategies' not in text


def test_rq1_wording_is_the_planted_question_everywhere():
    from web import pipeline
    rq1_text = pipeline.THESIS['rqs'][0]['text']
    assert 'sớm hơn hay chặn đường' in rq1_text and 'tốt hơn ngoài mẫu' not in rq1_text
    method = ' '.join(pipeline.THESIS['method'])
    assert 'placebo thay cho kiểm định SPA' in method and 'dự kiến' not in method
    assert 'Deflated Sharpe chỉ là phần bổ sung' in method


def test_feedback_step_names_cap_retries_correction_and_fallback():
    from strategy_workflows.BlueprintGeneration import MAX_GENERATED_TOKENS, MAX_REPLY_ATTEMPTS
    text = {s['stage']: s['text'] for s in thesis.feedback_steps(BudgetPlan(), 20)}['Phản hồi']
    assert thesis.num(MAX_GENERATED_TOKENS) in text and f'tối đa {MAX_REPLY_ATTEMPTS - 1} lần' in text
    assert 'yêu cầu sửa' in text and 'bỏ cửa sổ' in text and 'dùng lại bộ ban đầu' in text


def test_seed_counts_come_from_the_data(client):
    planted_text = client.get('/results/planted').text
    rq1_text = client.get('/results/rq1').text
    assert 'chỉ có 10 seed' in planted_text and 'vài chục' not in planted_text
    assert 'chạy 10 seed' in rq1_text and 'nhiều seed' not in rq1_text


def feedback_cell(fallback, error='', retry_errors=()):
    return json.dumps({'fallback': fallback, 'error': error, 'retry_errors': list(retry_errors), 'rejections': {},
                       'rejections_after_correction': {}})


def test_rq1_page_reads_feedback_health_from_runs_csv(results):
    cells = [(False,), (True, 'context_length', ['context_length']), (True, 'all_rejected'), (False, '', ['empty_reply'])]
    rows = [{'config': 'llm_mcts', 'ic': 0.1, 'formula': 'A1', 'seed': s, 'feedback': feedback_cell(*args)}
            for s, args in enumerate(cells, start=1)]
    rows.append({'config': 'mcts_only', 'ic': 0.1, 'formula': 'A1', 'seed': 1, 'feedback': '{}'})   # no feedback round
    pd.DataFrame(rows).to_csv(results / FOLDER / 'runs.csv', index=False)
    text = TestClient(web_app.create_app(str(results))).get('/results/rq1').text
    assert 'Vòng phản hồi của 4 lượt' in text and '2 lượt (50%) quay về bộ blueprint ban đầu' in text
    assert 'context_length 1, all_rejected 1' in text and '2 lượt phải hỏi lại' in text


def test_feedback_line_is_absent_without_the_column_or_the_file(results):
    pd.DataFrame([{'config': 'llm_mcts', 'ic': 0.1, 'formula': 'A1', 'seed': 1}]).to_csv(results / FOLDER / 'runs.csv', index=False)
    assert web_rq1.read_feedback(str(results / FOLDER)) is None
    assert 'Vòng phản hồi của' not in TestClient(web_app.create_app(str(results))).get('/results/rq1').text
    (results / FOLDER / 'runs.csv').unlink()
    assert web_rq1.read_feedback(str(results / FOLDER)) is None
    assert thesis.reading_feedback(None) == '' and thesis.reading_feedback({'runs': 0}) == ''


def test_placebo_page_reads_feedback_health_of_placebo_runs_only(tmp_path):
    write_walkforward(tmp_path)
    folder = tmp_path / 'walkforward' / 'llm_mcts'
    cells = [('placebo', 1, 1, feedback_cell(False)),
             ('placebo', 1, 2, feedback_cell(True, 'context_length', ['context_length'])),
             ('placebo', 2, 1, feedback_cell(False)), ('real', 0, 1, feedback_cell(True, 'all_rejected'))]
    pd.DataFrame([{'mode': m, 'placebo_set': k, 'window': w, 'seed': 1, 'feedback': f} for m, k, w, f in cells]
                 ).to_csv(folder / 'runs.csv', index=False)
    text = TestClient(web_app.create_app(str(tmp_path))).get('/results/placebo').text
    assert 'Vòng phản hồi của 3 lượt' in text and '1 lượt (33%)' in text and 'context_length 1' in text
    assert 'all_rejected' not in text
    pd.DataFrame([{'mode': 'placebo', 'placebo_set': 1, 'window': 1, 'seed': 1}]).to_csv(folder / 'runs.csv', index=False)
    assert 'Vòng phản hồi của' not in TestClient(web_app.create_app(str(tmp_path))).get('/results/placebo').text


FAKE_PDF = b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'


@pytest.fixture
def thesis_dir(tmp_path):
    folder = tmp_path / 'thesis_pdfs'
    folder.mkdir()
    (folder / 'Thesis.pdf').write_bytes(FAKE_PDF)
    (folder / 'Thesis_noDSR.pdf').write_bytes(FAKE_PDF + b'x')
    return folder


def test_thesis_page_lists_both_files_and_embeds_the_main_one(tmp_path, thesis_dir):
    page = TestClient(web_app.create_app(str(tmp_path), thesis_dir=str(thesis_dir))).get('/thesis')
    assert page.status_code == 200
    assert 'Mở toàn màn hình' in page.text and 'Tải về' in page.text
    assert '/thesis/download?version=nodsr' in page.text and '<object data="/thesis/pdf?version=main' in page.text
    assert 'chưa có bản PDF' not in page.text


def test_thesis_page_without_the_files_shows_waiting_state(tmp_path):
    page = TestClient(web_app.create_app(str(tmp_path), thesis_dir=str(tmp_path / 'none'))).get('/thesis')
    assert page.status_code == 200 and page.text.count('chưa có bản PDF') == 2
    assert '<object' not in page.text


def test_thesis_pdf_is_inline_and_not_cached(tmp_path, thesis_dir):
    client = TestClient(web_app.create_app(str(tmp_path), thesis_dir=str(thesis_dir)))
    for url, body in (('/thesis/pdf', FAKE_PDF), ('/thesis/pdf?version=main', FAKE_PDF),
                      ('/thesis/pdf?version=nodsr', FAKE_PDF + b'x')):
        response = client.get(url)
        assert response.status_code == 200 and response.content == body
        assert response.headers['content-type'] == 'application/pdf'
        assert response.headers['content-disposition'].startswith('inline')
        assert response.headers['cache-control'] == 'no-cache'


@pytest.mark.parametrize('version,name', [('main', 'NguyenTrungAnh_Thesis.pdf'),
                                          ('nodsr', 'NguyenTrungAnh_Thesis_noDSR.pdf')])
def test_thesis_download_is_an_attachment_with_fixed_name(tmp_path, thesis_dir, version, name):
    client = TestClient(web_app.create_app(str(tmp_path), thesis_dir=str(thesis_dir)))
    response = client.get('/thesis/download', params={'version': version})
    assert response.status_code == 200 and response.headers['content-type'] == 'application/pdf'
    disposition = response.headers['content-disposition']
    assert disposition.startswith('attachment') and name in disposition
    assert response.headers['cache-control'] == 'no-cache'


@pytest.mark.parametrize('url', ['/thesis/pdf?version=other', '/thesis/download?version=../../etc/passwd',
                                 '/thesis/pdf?version=Thesis.pdf'])
def test_thesis_unknown_version_gives_404(tmp_path, thesis_dir, url):
    assert TestClient(web_app.create_app(str(tmp_path), thesis_dir=str(thesis_dir))).get(url).status_code == 404


@pytest.mark.parametrize('url', ['/thesis/pdf', '/thesis/download?version=nodsr'])
def test_thesis_missing_file_gives_404(tmp_path, url):
    assert TestClient(web_app.create_app(str(tmp_path), thesis_dir=str(tmp_path / 'none'))).get(url).status_code == 404
