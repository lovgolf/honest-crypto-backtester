"""Walk-forward evaluation: pick parameters on a training window, then score them ONLY on the next unseen window."""
from itertools import product
from typing import Callable, Dict, List, Optional

import pandas as pd

from .costs import CostModel
from .engine import run_backtest


def walk_forward(df: pd.DataFrame, strategy: Callable[..., pd.Series], grid: Dict[str, list],
                 costs: Optional[CostModel] = None, train_bars: int = 1500, test_bars: int = 500,
                 min_train_trades: int = 10, **engine_kwargs) -> List[dict]:
    """Rolls a (train, test) window across df. For each fold the best grid point by TRAIN net P&L (after costs)
    is applied to the following TEST window. Returns one dict per fold. Only the test numbers are 'out of sample'.
    Indicators are computed on train+test together but only use past bars, so no test data leaks into training choices."""
    costs = costs or CostModel()
    names = list(grid)
    folds = []
    start = 0
    while start + train_bars + test_bars <= len(df):
        tr = df.iloc[start:start + train_bars]
        window = df.iloc[start:start + train_bars + test_bars]
        best, best_pnl = None, None
        for combo in product(*(grid[k] for k in names)):
            params = dict(zip(names, combo))
            res = run_backtest(tr, strategy(tr, **params), costs, **engine_kwargs)
            if len(res.trades) >= min_train_trades and (best_pnl is None or res.net_pnl > best_pnl):
                best, best_pnl = params, res.net_pnl
        if best is not None:
            sig = strategy(window, **best).iloc[train_bars:]
            test = df.iloc[start + train_bars:start + train_bars + test_bars]
            # a position cannot carry over a fold boundary: each test window starts flat
            res = run_backtest(test, sig, costs, **engine_kwargs)
            hold = test["close"].iloc[-1] / test["open"].iloc[0] - 1
            folds.append({"test_start": str(test.index[0].date()), "test_end": str(test.index[-1].date()),
                          "params": best, "train_pnl": round(best_pnl, 2), **{f"test_{k}": v for k, v in res.summary().items()},
                          "buy_hold_pct": round(100 * hold, 2)})
        start += test_bars
    return folds
