"""Walk-forward example on public Binance candles (no API key).

    python examples/walk_forward_sol.py [SYMBOL] [INTERVAL]

Compares, on the SAME out-of-sample windows: zero costs, realistic costs, 2x costs, and buy-and-hold.
The point is not the strategy. The point is how much the cost line moves the answer.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from honest_backtester import CostModel, binance_klines, breakout_trend, walk_forward  # noqa: E402

symbol = sys.argv[1] if len(sys.argv) > 1 else "SOLUSDT"
interval = sys.argv[2] if len(sys.argv) > 2 else "1h"
df = binance_klines(symbol, interval, days=730)
print(f"{symbol} {interval}: {len(df)} candles, {df.index[0].date()} to {df.index[-1].date()}")

grid = {"lookback": [10, 20, 40], "trend_len": [50, 100, 200]}
kw = dict(train_bars=4000, test_bars=1500, start_equity=1000.0, position_frac=0.5, stop_atr=2.0, target_atr=4.0, max_bars=48)
rows = {}
for label, costs in [("zero costs", CostModel.zero()), ("realistic costs", CostModel()), ("2x costs", CostModel().scaled(2))]:
    rows[label] = walk_forward(df, breakout_trend, grid, costs, **kw)

print("\nOut-of-sample windows (each starts flat with $1000):")
print(f"{'window':<25}{'zero':>9}{'real':>9}{'2x':>9}{'hold %':>9}{'trades':>8}  params chosen on train")
for z, r, d in zip(*rows.values()):
    print(f"{r['test_start']} - {r['test_end']:<11}{z['test_net_pnl']:>9.1f}{r['test_net_pnl']:>9.1f}{d['test_net_pnl']:>9.1f}"
          f"{r['buy_hold_pct']:>9.1f}{r['test_trades']:>8}  {r['params']}")
print("\nTotals across windows (net P&L in $, per $1000 start each window):")
for label, folds in rows.items():
    tot = sum(f["test_net_pnl"] for f in folds)
    print(f"  {label:<16}{tot:>9.1f}   profitable windows: {sum(f['test_net_pnl'] > 0 for f in folds)}/{len(folds)}")
real = rows["realistic costs"]
print(f"  costs paid (fees+slippage) in realistic runs: ${sum(f['test_costs_paid'] for f in real):.1f} over {sum(f['test_trades'] for f in real)} trades")
print("\nResults depend on the data window. This is a demonstration, not a recommendation.")
