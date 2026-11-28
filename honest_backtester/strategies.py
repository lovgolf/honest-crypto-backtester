"""A deliberately simple example strategy. It is here to show the engine, not to make money."""
import pandas as pd


def breakout_trend(df: pd.DataFrame, lookback: int = 20, trend_len: int = 100) -> pd.Series:
    """True on a bar whose close breaks above the previous `lookback` bars' high while above its EMA(trend_len).
    Everything uses only data up to and including this bar's close (the prior-high uses shift(1))."""
    prior_high = df["high"].rolling(lookback).max().shift(1)
    ema = df["close"].ewm(span=trend_len, adjust=False).mean()
    return ((df["close"] > prior_high) & (df["close"] > ema)).fillna(False)
