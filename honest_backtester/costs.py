"""Trading costs. Every cost is charged on every fill, and every one works against you."""
from dataclasses import dataclass


@dataclass(frozen=True)
class CostModel:
    fee_bps: float = 10.0            # exchange / pool fee per side, in basis points (1 bp = 0.01%)
    slippage_bps: float = 10.0       # price moves against you between decision and fill, per side
    fixed_fee: float = 0.0           # flat fee per side in quote currency (e.g. a network fee), 0 for most CEX spot
    touch_margin_bps: float = 5.0    # a limit target only counts as filled if price trades THROUGH it by this much
    stop_extra_slippage_bps: float = 10.0  # stops fill into a falling market, so they get extra slippage

    def scaled(self, k: float) -> "CostModel":
        """Same model with all costs multiplied by k (k=2 is a handy stress test)."""
        return CostModel(self.fee_bps * k, self.slippage_bps * k, self.fixed_fee * k,
                         self.touch_margin_bps, self.stop_extra_slippage_bps * k)

    @staticmethod
    def zero() -> "CostModel":
        """No costs at all. Only useful to show how much of a backtest profit is costs."""
        return CostModel(0.0, 0.0, 0.0, 0.0, 0.0)

    def buy_price(self, price: float) -> float:
        return price * (1 + self.slippage_bps / 1e4)

    def sell_price(self, price: float, is_stop: bool = False) -> float:
        extra = self.stop_extra_slippage_bps if is_stop else 0.0
        return price * (1 - (self.slippage_bps + extra) / 1e4)

    def fee(self, notional: float) -> float:
        return notional * self.fee_bps / 1e4 + self.fixed_fee
