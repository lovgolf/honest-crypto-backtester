# Why most trading bots lose after costs

This is a plain-language note, backed by the walk-forward example in this repo (`docs/example_output.txt`).
It is not financial advice, and nothing here proves a strategy will or won't work in future.

## 1. Costs are paid on every trade, win or lose

Each round trip pays four things:

| Cost | What it is | Typical size |
|---|---|---|
| Fee | Exchange or pool fee, charged on both the buy and the sell | 0.05% to 1% per side |
| Slippage | You get a slightly worse price than the one you saw | 0.05% to several % per side (much worse on small tokens) |
| Spread | The gap between the best buy and sell price | small on SOL/BTC, large on thin tokens |
| Fixed fees | Network fees, priority tips | tiny in dollars, big when your trade is small |

A strategy that trades often needs to earn more than these on every trade just to break even. With 0.2% fee+slippage per side,
each round trip starts about 0.4% in the hole. If your average winning trade is only a bit bigger than that, costs eat most of it.

## 2. Backtests flatter you in quiet ways

Common shortcuts that create fake profit:

- **Filling at the signal candle's close.** In real life, you only learn the close after it happens. The earliest honest fill is the next open.
- **Assuming the high or low is a fill.** Candles show that price *touched* a level, not that your order was filled there.
  A limit sell at the high is filled only if the price trades through it and your order is at the front of the queue.
- **Stops that fill exactly at the stop price.** In a gap or fast drop, you get filled at a worse price.
- **Stop and target in the same candle.** The candle doesn't say which came first. The honest assumption is the bad one (stop first).
- **Zero or tiny cost assumptions.**

This engine fixes all five; see the "honesty rules" at the top of `honest_backtester/engine.py` and the matching tests in `tests/test_engine.py`.

## 3. Picking the best settings on past data is a trap

Try enough settings and one will look great by luck. That is overfitting. The remedy used here is **walk-forward testing**:
choose settings on one window, then score them only on the next, unseen window, and repeat. If a strategy's edge disappears
out-of-sample, it was probably noise.

## 4. What the example in this repo shows

`examples/walk_forward_sol.py` runs a plain breakout-and-trend strategy on two years of hourly SOL/USDT candles (public Binance data).
Settings are re-chosen on each training window. Output from one run (28 Nov 2026), per $1,000 start per window, 9 out-of-sample windows:

| Cost assumption | Total net P&L | Profitable windows |
|---|---|---|
| Zero costs | +$388 | 6 of 9 |
| Realistic costs (0.10% fee + 0.10% slippage per side, extra on stops) | −$362 | 3 of 9 |
| Double those costs | −$900 | 1 of 9 |

Same trades, same signals. Only the cost line changed, and the strategy went from "looks decent" to "loses money".
In the realistic run, fees and slippage added up to about $589 over 262 trades, which is more than the zero-cost profit.
(See `docs/example_output.txt` for the full table.)

Caveats, to stay honest:

- This is one asset, one strategy, one period. It shows the *effect of costs*, not that all strategies fail.
- The cost numbers are assumptions, and real costs can be lower on liquid pairs with a maker fee or higher on small tokens.
- Nine windows is a small sample. Don't read too much into the exact figures.
- The strategy is a simple example chosen for clarity. It was not tuned to look bad.

## 5. Practical checklist before trusting any backtest

1. Does it fill on the next bar, with fees and slippage on every fill?
2. Are stops, gaps and same-candle ambiguity handled pessimistically?
3. Is the result still positive at 2x costs?
4. Is it positive out-of-sample (walk-forward), not just on the data it was tuned on?
5. Is it still positive if you remove its 2 best trades?
6. How many trades are there? Under about 30, treat it as noise.
7. Does it beat just holding the asset, after costs?
8. Then paper trade it forward for a while before risking money, and expect live results to be worse than the backtest.
