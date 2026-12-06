"""strategy.py - the rules that create BUY/SELL ideas."""
from dataclasses import dataclass
from indicators import sma, rsi, atr


@dataclass
class Signal:
    symbol: str
    action: str     # "BUY", "SELL" or "HOLD"
    price: float    # latest close
    atr: float      # latest ATR
    rsi: float      # latest RSI
    reason: str


def make_signal(symbol, bars, cfg, holding):
    """Study the latest bars and suggest an action."""
    need = cfg.slow + cfg.cross_window + 1
    if len(bars) < need:
        return Signal(symbol, "HOLD", 0.0, 0.0, 0.0,
                      "not enough data")
    close = bars["close"]
    fast = sma(close, cfg.fast)
    slow = sma(close, cfg.slow)
    r = float(rsi(close, cfg.rsi_len).iloc[-1])
    a = float(atr(bars, cfg.atr_len).iloc[-1])
    price = float(close.iloc[-1])
    up_now = fast.iloc[-1] > slow.iloc[-1]

    if holding:
        if not up_now:
            return Signal(symbol, "SELL", price, a, r,
                          "fast average fell below slow")
        return Signal(symbol, "HOLD", price, a, r,
                      "trend still up")

    w = cfg.cross_window
    was_down = fast.iloc[-w - 1] <= slow.iloc[-w - 1]
    fresh_cross = up_now and was_down
    if fresh_cross and r < cfg.rsi_max_buy \
            and price > slow.iloc[-1]:
        return Signal(symbol, "BUY", price, a, r,
                      "fresh uptrend cross")
    return Signal(symbol, "HOLD", price, a, r, "no setup")


def market_up(bars, n=200):
    """Is the reference market above its long average?"""
    if len(bars) < n:
        return True          # not enough data: stay neutral
    close = bars["close"]
    return bool(close.iloc[-1] > sma(close, n).iloc[-1])
