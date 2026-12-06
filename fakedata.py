"""fakedata.py - made-up prices so you can test offline."""
import numpy as np
import pandas as pd


def make_bars(n=700, seed=1, start=100.0, vol=0.012):
    """Random daily bars that drift up and down in waves."""
    rng = np.random.default_rng(seed)
    wave = np.sin(np.arange(n) / 80.0 + seed)
    rets = rng.normal(0.0004 + 0.0012 * wave, vol, n)
    close = start * np.exp(np.cumsum(rets))
    prev = np.r_[start, close[:-1]]
    open_ = prev * (1 + rng.normal(0, 0.002, n))
    spread = np.abs(rng.normal(0, vol / 2, n)) * close
    high = np.maximum(open_, close) + spread
    low = np.minimum(open_, close) - spread
    dates = pd.bdate_range("2022-01-03", periods=n)
    return pd.DataFrame({
        "open": open_, "high": high, "low": low,
        "close": close,
        "volume": rng.integers(1_000_000, 5_000_000, n),
    }, index=dates)


def make_universe(symbols, n=700, seed=1):
    return {s: make_bars(n, seed + i * 7)
            for i, s in enumerate(symbols)}
