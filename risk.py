"""risk.py - the rules that protect your money."""
import os
from dataclasses import dataclass
from math import floor


@dataclass
class Decision:
    ok: bool
    qty: int
    stop: float
    why: str


class RiskManager:
    def __init__(self, cfg):
        self.cfg = cfg

    def halt_reason(self, equity, day_start, peak):
        """A reason to stop opening trades, or None."""
        c = self.cfg
        if os.path.exists(c.stop_file):
            return "STOP file found"
        floor_dd = peak * (1 - c.max_drawdown_halt)
        if peak > 0 and equity < floor_dd:
            return "max drawdown reached"
        floor_day = day_start * (1 - c.daily_loss_limit)
        if day_start > 0 and equity < floor_day:
            return "daily loss limit reached"
        return None

    def size_buy(self, sig, equity, cash, n_open):
        """How many shares may we buy? (whole shares)"""
        c = self.cfg
        if n_open >= c.max_open:
            return Decision(False, 0, 0.0,
                            "too many positions")
        dist = c.atr_stop_mult * sig.atr
        if dist <= 0 or sig.price <= 0:
            return Decision(False, 0, 0.0, "bad price or ATR")
        stop = sig.price - dist
        if stop <= 0:
            return Decision(False, 0, 0.0, "stop below zero")
        by_risk = floor(equity * c.risk_per_trade / dist)
        by_size = floor(equity * c.max_position_pct
                        / sig.price)
        spendable = cash - equity * c.min_cash_pct
        by_cash = floor(spendable / sig.price)
        qty = min(by_risk, by_size, by_cash)
        if qty < 1:
            return Decision(False, 0, stop,
                            "size is under 1 share")
        return Decision(True, qty, round(stop, 2), "ok")
