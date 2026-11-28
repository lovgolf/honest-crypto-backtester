# honest-crypto-backtester

A small Python backtester built around one idea: **a backtest should be harder on your strategy than the real market is.**
It charges fees and slippage on every fill and never assumes you got the best price a candle printed.

No exchange connection, no keys, no wallet. It only reads historical candles.

## What makes it "honest"

1. Signals are computed on a **completed** bar and filled at the **next bar's open**.
2. Every fill pays **slippage against you plus a fee** (stops pay extra slippage).
3. A stop that is **gapped through** fills at the worse open, not the stop price.
4. If one candle contains both stop and target, the **stop is assumed to hit first**.
5. A limit target only fills if the high trades **through** it by a margin; touching it is not a fill.
6. Candle highs and lows are **never** used as fill prices.
7. **Walk-forward** helper: choose settings on a training window, score only on the next unseen window.

Each rule has a test in `tests/test_engine.py`.

## Quick start

Python 3.9+, `pip install numpy pandas`.

```bash
git clone https://github.com/lovgolf/honest-crypto-backtester
cd honest-crypto-backtester
pip install -r requirements.txt

python -m unittest discover -s tests -v      # offline tests
python examples/walk_forward_sol.py          # downloads ~2 years of public SOL/USDT candles, runs walk-forward
```

```python
from honest_backtester import CostModel, run_backtest, breakout_trend, binance_klines

df = binance_klines("SOLUSDT", "1h", days=365)          # public data, cached in data_cache/
result = run_backtest(df, breakout_trend(df), CostModel(fee_bps=10, slippage_bps=10))
print(result.summary())
```

Bring your own strategy: any function that returns a boolean Series (True on bars whose close gives a buy signal).

## Read the write-up

[`docs/why_most_bots_lose.md`](docs/why_most_bots_lose.md) explains why most bots lose after costs, using the walk-forward example.
In the sample run, the same trades went from +$388 with zero costs to −$362 with realistic costs.

## Limits

Long-only, one position at a time, simple ATR stops, candle data only (no order book, no partial fills, no funding,
no taxes). It is a teaching tool and a sanity check, not a production simulator.

## Disclaimer

For education and research only. **Not financial advice.** No profit is promised or implied; the example strategy is
there to demonstrate the engine and loses money in the sample run. Past results do not predict future results.

## License

MIT, see [LICENSE](LICENSE).
