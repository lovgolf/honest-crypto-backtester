![banner](assets/banner.png)

# honest-crypto-backtester

[![tests](https://github.com/lovgolf/honest-crypto-backtester/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/lovgolf/honest-crypto-backtester/actions/workflows/tests.yml) ![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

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

## More free tools

Read-only research tools from the same author. None of them trade, sign or need a wallet.

- [solana-token-safety-check](https://github.com/lovgolf/solana-token-safety-check): mint/freeze authority, transfer fee, LP locked %, top holders for any Solana token
- [liquidity-volume-check](https://github.com/lovgolf/liquidity-volume-check): 24h volume vs pool liquidity, with a wash-volume warning
- [trading-repo-safety-scanner](https://github.com/lovgolf/trading-repo-safety-scanner): scan a "free trading bot" repo for key-stealing code before you run it
- [backtest-fee-reality-check](https://github.com/lovgolf/backtest-fee-reality-check): see how fees and slippage turn a "winning" backtest into a loser
- [lookahead-bias-checker](https://github.com/lovgolf/lookahead-bias-checker): find backtests that secretly use tomorrow's price
- [awesome-solana-token-safety](https://github.com/lovgolf/awesome-solana-token-safety): free checks to run before buying a Solana token, and their limits
- [solana-copytrade-wallet-grader](https://github.com/lovgolf/solana-copytrade-wallet-grader): grade whether copying a Solana wallet would still pay when you arrive late
- [solana-rugcheck-toolkit](https://github.com/lovgolf/solana-rugcheck-toolkit) · [paper-trading-bot-template](https://github.com/lovgolf/paper-trading-bot-template) · [crypto-trading-research-notes](https://github.com/lovgolf/crypto-trading-research-notes)

## License

MIT, see [LICENSE](LICENSE).
