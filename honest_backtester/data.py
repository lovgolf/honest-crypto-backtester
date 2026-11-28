"""Public data helpers: Binance's key-less market-data endpoint, plus synthetic prices for offline tests."""
import json
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

URL = "https://data-api.binance.vision/api/v3/klines"


def binance_klines(symbol: str = "SOLUSDT", interval: str = "4h", days: int = 730, cache_dir: str = "data_cache") -> pd.DataFrame:
    """Download public candles (no API key). Cached under cache_dir so reruns are offline and repeatable."""
    cache = Path(cache_dir) / f"{symbol}_{interval}_{days}d.csv"
    if cache.exists():
        return pd.read_csv(cache, index_col=0, parse_dates=True)
    end = int(time.time() * 1000)
    start = end - days * 86_400_000
    rows = []
    while start < end:
        with urllib.request.urlopen(f"{URL}?symbol={symbol}&interval={interval}&startTime={start}&limit=1000", timeout=30) as r:
            chunk = json.loads(r.read().decode())
        if not chunk:
            break
        rows += chunk
        start = chunk[-1][0] + 1
        if len(chunk) < 1000:
            break
        time.sleep(0.2)
    df = pd.DataFrame(rows).iloc[:, :6]
    df.columns = ["t", "open", "high", "low", "close", "volume"]
    df = df.astype(float)
    df.index = pd.to_datetime(df.pop("t"), unit="ms", utc=True)
    cache.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(cache)
    return df


def synthetic_prices(n: int = 2000, drift: float = 0.0, vol: float = 0.01, seed: int = 0) -> pd.DataFrame:
    """Random-walk candles with no edge by construction. Used by tests: a strategy should NOT profit here."""
    rng = np.random.default_rng(seed)
    close = 100 * np.exp(np.cumsum(rng.normal(drift, vol, n)))
    open_ = np.concatenate([[100.0], close[:-1]]) * np.exp(rng.normal(0, vol / 4, n))
    wick = np.abs(rng.normal(0, vol / 2, n))
    high = np.maximum(open_, close) * (1 + wick)
    low = np.minimum(open_, close) * (1 - wick)
    idx = pd.date_range("2024-01-01", periods=n, freq="4h", tz="UTC")
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": 1.0}, index=idx)
