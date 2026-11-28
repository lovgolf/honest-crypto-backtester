import os
import sys
import unittest

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from honest_backtester import CostModel, run_backtest, breakout_trend, synthetic_prices, walk_forward  # noqa: E402


def bars(rows):
    idx = pd.date_range("2024-01-01", periods=len(rows), freq="4h", tz="UTC")
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx)


def flat_then(rows):
    """20 flat warm-up bars (ATR = 2) followed by the test rows."""
    return bars([(100, 101, 99, 100)] * 20 + rows)


def entry_at(df, k):
    s = pd.Series(False, index=df.index)
    s.iloc[k] = True
    return s


class Engine(unittest.TestCase):
    def test_entry_is_next_open_not_signal_close(self):
        df = flat_then([(100, 101, 99, 100), (110, 111, 109, 110)] + [(110, 111, 109, 110)] * 3)
        res = run_backtest(df, entry_at(df, 20), CostModel.zero(), stop_atr=100, target_atr=None, max_bars=2)
        self.assertAlmostEqual(res.trades[0].entry_price, 110.0)  # next open, not the signal close of 100

    def test_costs_reduce_profit(self):
        df = synthetic_prices(1500, drift=0.0005, seed=1)
        sig = breakout_trend(df, 20, 100)
        free = run_backtest(df, sig, CostModel.zero())
        paid = run_backtest(df, sig, CostModel())
        self.assertLess(paid.net_pnl, free.net_pnl)
        self.assertGreater(paid.costs_paid, 0)

    def test_stop_before_target_in_same_candle(self):
        # ATR is 2: stop = 100-4 = 96, target = 100+8 = 108. The candle spans both, the stop must win.
        df = flat_then([(100, 100, 100, 100), (100, 100, 100, 100), (100, 120, 90, 100), (100, 100, 100, 100)])
        res = run_backtest(df, entry_at(df, 20), CostModel.zero(), stop_atr=2, target_atr=4, max_bars=10)
        self.assertEqual(res.trades[0].exit_reason, "stop")

    def test_gap_through_stop_fills_at_open(self):
        df = flat_then([(100, 100, 100, 100), (100, 100, 100, 100), (90, 91, 89, 90), (90, 90, 90, 90)])
        res = run_backtest(df, entry_at(df, 20), CostModel.zero(), stop_atr=2, target_atr=None, max_bars=10)
        self.assertEqual(res.trades[0].exit_reason, "stop")
        self.assertAlmostEqual(res.trades[0].exit_price, 90.0)  # the open, NOT the 96 stop price

    def test_touching_target_is_not_a_fill(self):
        # high reaches exactly the target (108) but not through it by the 5 bp margin -> no fill
        df = flat_then([(100, 101, 99, 100), (100, 100, 100, 100), (100, 108, 99.5, 100), (100, 100, 99.5, 100)])
        res = run_backtest(df, entry_at(df, 20), CostModel(0, 0, 0, 5, 0), stop_atr=2, target_atr=4, max_bars=2)
        self.assertNotEqual(res.trades[0].exit_reason, "target")
        # ...but trading through it by more than the margin does fill
        df2 = flat_then([(100, 101, 99, 100), (100, 100, 100, 100), (100, 109, 99.5, 100), (100, 100, 99.5, 100)])
        res2 = run_backtest(df2, entry_at(df2, 20), CostModel(0, 0, 0, 5, 0), stop_atr=2, target_atr=4, max_bars=2)
        self.assertEqual(res2.trades[0].exit_reason, "target")

    def test_no_edge_in_random_data_after_costs(self):
        losses = 0
        for seed in range(8):
            df = synthetic_prices(2500, seed=seed)
            res = run_backtest(df, breakout_trend(df), CostModel())
            losses += res.net_pnl < 0
        self.assertGreaterEqual(losses, 6)  # costs make a no-edge strategy lose most of the time

    def test_walk_forward_runs(self):
        df = synthetic_prices(2500, seed=3)
        folds = walk_forward(df, breakout_trend, {"lookback": [10, 20], "trend_len": [50]}, train_bars=1000, test_bars=500)
        self.assertGreaterEqual(len(folds), 2)
        self.assertIn("test_net_pnl", folds[0])


if __name__ == "__main__":
    unittest.main()
