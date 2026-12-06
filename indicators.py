"""indicators.py - turn prices into simple signals."""
import pandas as pd


def sma(series, n):
    """Simple moving average of the last n values."""
    return series.rolling(n).mean()


def rsi(close, n=14):
    """Relative Strength Index, from 0 to 100."""
    change = close.diff()
    gain = change.clip(lower=0)
    loss = -change.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / n, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / n, adjust=False).mean()
    rs = avg_gain / avg_loss
    out = 100 - 100 / (1 + rs)
    out[avg_loss == 0] = 100.0
    return out


def atr(df, n=14):
    """Average True Range: a typical day's price swing."""
    prev = df["close"].shift()
    ranges = pd.concat([
        df["high"] - df["low"],
        (df["high"] - prev).abs(),
        (df["low"] - prev).abs(),
    ], axis=1)
    true_range = ranges.max(axis=1)
    return true_range.ewm(alpha=1 / n, adjust=False).mean()
