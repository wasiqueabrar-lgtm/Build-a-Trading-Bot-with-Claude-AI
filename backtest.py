"""backtest.py - replay the past to test your rules.

Signals use TODAY's close. Orders fill at TOMORROW's open,
so the test never peeks into the future.
"""
import sys
from math import sqrt
import pandas as pd
from config import load_config
from risk import RiskManager
from broker import SimBroker
from brain import OfflineAnalyst
from engine import plan_orders
import fakedata


def run_backtest(bars, cfg, analyst="offline"):
    if analyst == "offline":
        analyst = OfflineAnalyst()
    risk = RiskManager(cfg)
    broker = SimBroker(cfg)
    all_days = set()
    for b in bars.values():
        all_days |= set(b.index)
    days = sorted(all_days)
    pending, curve = [], []
    prev_eq = peak = cfg.start_cash
    for day in days:
        rows = {s: b.loc[day] for s, b in bars.items()
                if day in b.index}
        # 1) fill yesterday's orders at today's open
        opens = {s: r["open"] for s, r in rows.items()}
        broker.set_prices(opens, day)
        for act, sym, qty, stop in pending:
            if sym not in rows:
                continue
            if act == "SELL":
                broker.sell(sym)
            else:
                try:
                    broker.buy(sym, qty, stop)
                except ValueError:
                    pass          # not enough cash: skip
        # 2) stops can trigger during the day
        broker.apply_stops(rows)
        # 3) mark everything to today's close
        closes = {s: r["close"] for s, r in rows.items()}
        broker.set_prices(closes, day)
        eq = broker.equity()
        peak = max(peak, eq)
        curve.append((day, eq, len(broker.pos)))
        # 4) decide tomorrow's orders from today's data
        halt = risk.halt_reason(eq, prev_eq, peak)
        hist = {s: b.loc[:day].tail(300)
                for s, b in bars.items() if day in b.index}
        pending, _ = plan_orders(hist, cfg, eq, broker.cash(),
                                 broker.positions(), halt,
                                 analyst, risk)
        prev_eq = eq
    return summarize(curve, broker.trades, bars, cfg), broker


def summarize(curve, trades, bars, cfg):
    eq = pd.Series([c[1] for c in curve],
                   index=[c[0] for c in curve])
    daily = eq.pct_change().dropna()
    sd = daily.std()
    sharpe = 0.0
    if sd > 0:
        sharpe = daily.mean() / sd * sqrt(252)
    wins = [t["pnl"] for t in trades if t["pnl"] > 0]
    loss = [-t["pnl"] for t in trades if t["pnl"] <= 0]
    n = len(trades)
    pf = sum(wins) / sum(loss) if sum(loss) > 0 else None
    drawdown = (eq / eq.cummax() - 1).min() * 100
    warm = cfg.slow + cfg.cross_window + 1
    first = curve[min(warm, len(curve) - 1)][0]
    hold = []
    for b in bars.values():
        later = b.loc[first:]["close"]
        hold.append(later.iloc[-1] / later.iloc[0] - 1)
    invested = sum(1 for c in curve if c[2] > 0)
    total = (eq.iloc[-1] / cfg.start_cash - 1) * 100
    return {
        "final_equity": round(float(eq.iloc[-1]), 2),
        "return_pct": round(float(total), 1),
        "buy_hold_pct": round(sum(hold) / len(hold) * 100, 1),
        "max_drawdown_pct": round(float(drawdown), 1),
        "sharpe": round(float(sharpe), 2),
        "trades": n,
        "win_rate_pct": round(len(wins) / n * 100) if n else 0,
        "profit_factor": round(pf, 2) if pf else None,
        "days_invested_pct": round(invested / len(curve) * 100),
    }


def show(result):
    print("-" * 36)
    for key, val in result.items():
        print(f"{key:<20}{val}")
    print("-" * 36)


if __name__ == "__main__":
    cfg = load_config()
    if "--alpaca" in sys.argv:
        import data
        bars = data.get_bars_alpaca(cfg.symbols, days=1500)
    else:
        bars = fakedata.make_universe(cfg.symbols)
        print("Using FAKE data. Results mean nothing!")
    result, _ = run_backtest(bars, cfg)
    show(result)
