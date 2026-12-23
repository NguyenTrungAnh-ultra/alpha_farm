"""Read the frozen real walk-forward returns and derive the chapter's results."""

import json
from pathlib import Path
from typing import Dict, Optional

import numpy as np
import pandas as pd

from strategy_workflows.WalkForward import (DEFAULT_SEEDS, N_WINDOWS, PLACEBO_MCTS_SEED, RETURN_FIELDS,
                                            annualised_sharpe, seeds_for)

CONFIGS = ('llm_mcts', 'mcts_only', 'random', 'llm_only', 'tsmom', 'buy_hold')


def read_returns(path: Path) -> pd.DataFrame:
    """Real daily returns by (date, window) and seed, empty when the file or panel is incomplete."""
    try:
        frame = pd.read_csv(path, usecols=RETURN_FIELDS)
    except (OSError, ValueError):
        return pd.DataFrame()
    columns = ['date', 'window', 'seed', 'return']
    real = frame.loc[frame['mode'] == 'real', columns].copy()
    real['date'] = pd.to_datetime(real['date'], format='%Y-%m-%d', errors='coerce')
    for key in columns[1:]:
        real[key] = pd.to_numeric(real[key], errors='coerce')
    if real.empty or real['date'].isna().any() or not np.isfinite(real[columns[1:]]).all(axis=None):
        return pd.DataFrame()
    real = real.drop_duplicates(subset=['date', 'window', 'seed'], keep='last')
    panel = real.pivot(index=['date', 'window'], columns='seed', values='return').sort_index()
    if panel.index.get_level_values('date').has_duplicates or panel.isna().any(axis=None):
        return pd.DataFrame()
    return panel


def read_frozen(results_root: str) -> Optional[Dict]:
    """The freeze record of the real run; None when frozen.json is missing, unreadable or not a JSON object."""
    try:
        record = json.loads((Path(results_root) / 'walkforward' / 'frozen.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return record if isinstance(record, dict) else None


def equity_curve(returns: pd.Series) -> pd.Series:
    # The workflow measures daily P&L against initial capital.
    return 1 + returns.cumsum()


def config_result(panel: pd.DataFrame) -> Dict:
    """Average seed Sharpes within each window and measure the daily mean series over the full run."""
    window_sharpes = panel.groupby(level='window').agg(annualised_sharpe).mean(axis=1)
    mean_returns = panel.mean(axis=1).droplevel('window')
    curve = equity_curve(mean_returns)
    return {'window_sharpes': window_sharpes.to_dict(), 'seed_sharpes': panel.agg(annualised_sharpe).to_dict(),
            'mean_returns': mean_returns, 'curve': curve, 'sharpe': annualised_sharpe(mean_returns),
            'max_drawdown': float(100 * (curve - curve.cummax()).min())}


def read_results(results_root: str) -> Optional[Dict]:
    """Read the fixed set of thesis configurations on their shared out-of-sample calendar."""
    folder = Path(results_root) / 'walkforward'
    panels = {config: read_returns(folder / config / 'returns.csv') for config in CONFIGS}
    reference = panels['llm_mcts']
    if any(panel.empty or not panel.index.equals(reference.index) or list(panel.columns) != seeds_for(config, DEFAULT_SEEDS)
           for config, panel in panels.items()):
        return None
    window_starts = reference.index.to_frame(index=False).groupby('window')['date'].min()
    if list(window_starts.index) != list(range(1, N_WINDOWS + 1)):
        return None
    seed1 = reference[PLACEBO_MCTS_SEED].droplevel('window')
    return {'configs': {config: config_result(panel) for config, panel in panels.items()},
            'window_starts': window_starts.to_dict(), 'placebo_seed': PLACEBO_MCTS_SEED,
            'seed1_curve': equity_curve(seed1)}
