"""Bar-by-bar, long-only, one-position backtest engine.

Honesty rules (each one is a common source of fake profit when it is skipped):
  1. A signal is computed on a COMPLETED bar and filled at the NEXT bar's open, never at the signal bar's close.
  2. Every fill pays slippage against you plus a fee. Stops pay extra slippage.
  3. A stop that is gapped through fills at the (worse) open, not at the stop price.
  4. If the same candle contains both the stop and the target, the STOP is assumed to hit first.
  5. A limit target is filled only if the high trades through it by `touch_margin_bps`. Touching it is not enough.
  6. We never assume a fill at a candle's high or low.
"""
from dataclasses import dataclass, field
from typing import List, Optional

import numpy as np
import pandas as pd

from .costs import CostModel


@dataclass
class Trade:
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp
    entry_price: float
    exit_price: float
    qty: float
    pnl: float          # after all fees and slippage
    exit_reason: str    # stop | target | time | end


@dataclass
class BacktestResult:
    trades: List[Trade]
    equity: pd.Series
    start_equity: float
    costs_paid: float = 0.0

    @property
    def end_equity(self) -> float:
        return float(self.equity.iloc[-1])

    @property
    def net_pnl(self) -> float:
        return self.end_equity - self.start_equity

    @property
    def max_drawdown(self) -> float:
        peak = self.equity.cummax()
        return float((peak - self.equity).max())

    @property
    def win_rate(self) -> float:
        return float(np.mean([t.pnl > 0 for t in self.trades])) if self.trades else 0.0

    def summary(self) -> dict:
        return {"trades": len(self.trades), "net_pnl": round(self.net_pnl, 2),
                "return_pct": round(100 * self.net_pnl / self.start_equity, 2),
                "max_drawdown": round(self.max_drawdown, 2), "win_rate_pct": round(100 * self.win_rate, 1),
                "costs_paid": round(self.costs_paid, 2)}


def _atr(df: pd.DataFrame, n: int) -> pd.Series:
    pc = df["close"].shift(1)
    tr = pd.concat([df["high"] - df["low"], (df["high"] - pc).abs(), (df["low"] - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()


def run_backtest(df: pd.DataFrame, entries: pd.Series, costs: Optional[CostModel] = None,
                 start_equity: float = 1000.0, position_frac: float = 0.5,
                 stop_atr: float = 2.0, target_atr: Optional[float] = 4.0, max_bars: int = 48,
                 atr_len: int = 14) -> BacktestResult:
    """df: columns open, high, low, close with a DatetimeIndex. entries: boolean Series aligned with df,
    True on a bar whose CLOSE produced a signal. Returns trades and the equity curve (marked to close).
    `costs_paid` in the result = fees + slippage, so you can see how much of the gross move the market kept."""
    costs = costs or CostModel()
    atr_v = _atr(df, atr_len).to_numpy(float)
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    sig = entries.reindex(df.index).fillna(False).to_numpy(bool)
    n = len(df)
    state = {"cash": start_equity, "paid": 0.0}
    equity = np.empty(n)
    trades: List[Trade] = []
    pos = None

    def close_position(i: int, raw_price: float, reason: str, is_stop: bool = False):
        nonlocal pos
        px = costs.sell_price(raw_price, is_stop)
        gross = pos["qty"] * px
        fee = costs.fee(gross)
        state["cash"] += gross - fee
        state["paid"] += fee + pos["qty"] * (raw_price - px)   # fee + slippage on the way out
        trades.append(Trade(df.index[pos["i"]], df.index[i], pos["fill_entry"], px, pos["qty"],
                            gross - fee - pos["cost"], reason))
        pos = None

    for i in range(n):
        if pos is not None:
            pos["bars"] += 1
            if l[i] <= pos["stop"]:                       # rule 4: stop first
                close_position(i, min(o[i], pos["stop"]), "stop", is_stop=True)   # rule 3: gap -> open
            elif pos["target"] is not None and h[i] >= pos["target"] * (1 + costs.touch_margin_bps / 1e4):
                close_position(i, max(o[i], pos["target"]), "target")             # rule 5
            elif pos["bars"] >= max_bars:
                close_position(i, c[i], "time")
        # rule 1: a signal on bar i-1's close is filled at bar i's open
        if pos is None and i > 0 and sig[i - 1] and not np.isnan(atr_v[i - 1]):
            fill = costs.buy_price(o[i])
            qty = state["cash"] * position_frac / fill
            fee = costs.fee(qty * fill)
            if qty > 0 and state["cash"] >= qty * fill + fee:
                state["cash"] -= qty * fill + fee
                state["paid"] += fee + qty * (fill - o[i])
                a = atr_v[i - 1]
                pos = {"qty": qty, "fill_entry": fill, "cost": qty * fill + fee, "i": i, "bars": 0,
                       "stop": o[i] - stop_atr * a,
                       "target": (o[i] + target_atr * a) if target_atr else None}
                if l[i] <= pos["stop"]:    # the entry candle itself may hit the stop (order inside a candle unknown)
                    close_position(i, min(o[i], pos["stop"]), "stop", is_stop=True)
        equity[i] = state["cash"] + (pos["qty"] * c[i] if pos else 0.0)
    if pos is not None:                      # close any open position at the last close, with costs
        close_position(n - 1, c[-1], "end")
        equity[-1] = state["cash"]
    return BacktestResult(trades, pd.Series(equity, index=df.index), start_equity, state["paid"])
