"""data.py - get daily price bars."""
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import pandas as pd

NY = ZoneInfo("America/New_York")
COLS = ["open", "high", "low", "close", "volume"]


def load_csv(path):
    """CSV with: date,open,high,low,close,volume"""
    df = pd.read_csv(path, parse_dates=["date"])
    return df.set_index("date").sort_index()[COLS]


def drop_partial(df):
    """Drop today's unfinished bar while the market is open."""
    if df.empty:
        return df
    now = datetime.now(NY)
    after_close = (now.hour, now.minute) >= (16, 5)
    closed = now.hour > 16 or after_close
    if df.index[-1].date() == now.date() and not closed:
        return df.iloc[:-1]
    return df


def get_bars_alpaca(symbols, days=420):
    """Daily bars for each symbol -> {symbol: DataFrame}."""
    from alpaca.data.historical import (
        StockHistoricalDataClient)
    from alpaca.data.requests import StockBarsRequest
    from alpaca.data.timeframe import TimeFrame
    from alpaca.data.enums import DataFeed
    client = StockHistoricalDataClient(
        os.environ["ALPACA_KEY"], os.environ["ALPACA_SECRET"])
    end = datetime.now(timezone.utc) - timedelta(minutes=20)
    req = StockBarsRequest(
        symbol_or_symbols=list(symbols),
        timeframe=TimeFrame.Day,
        start=end - timedelta(days=days), end=end,
        feed=DataFeed.IEX,
    )
    raw = client.get_stock_bars(req).df
    out = {}
    for sym in symbols:
        if sym not in raw.index.get_level_values(0):
            continue
        df = raw.loc[sym][COLS].copy()
        idx = pd.DatetimeIndex(df.index)
        df.index = idx.tz_localize(None)
        out[sym] = drop_partial(df)
    return out
