"""bot.py - the daily trading bot.

python bot.py --sim     fake data, fake broker (no accounts)
python bot.py --once    one cycle using Alpaca (PAPER mode)
python bot.py --loop    run every weekday after the close
python bot.py --live    REAL money (read chapter 27 first!)
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from config import load_config
from risk import RiskManager
from engine import plan_orders
from brain import ClaudeAnalyst, OfflineAnalyst
from journal import Journal
import broker as brokers
import data
import fakedata
import notify

NY = ZoneInfo("America/New_York")
STATE = Path("state.json")


def load_state(path):
    if path and path.exists():
        return json.loads(path.read_text())
    return {}


def run_once(cfg, broker, analyst, bars, journal,
             state_path=STATE, mode=None):
    mode = mode or ("live" if cfg.live else "paper")
    ref = bars.get("SPY", next(iter(bars.values())))
    last_bar = str(ref.index[-1].date())
    st = load_state(state_path)
    if st.get("last_bar") == last_bar:
        print(f"Already handled {last_bar}. Nothing to do.")
        return []
    equity, cash = broker.equity(), broker.cash()
    peak = max(st.get("peak", equity), equity)
    prev = st.get("prev_equity", equity)
    halt = RiskManager(cfg).halt_reason(equity, prev, peak)
    orders, notes = plan_orders(
        bars, cfg, equity, cash, broker.positions(), halt,
        analyst, RiskManager(cfg))
    for act, sym, qty, stop in orders:
        if act == "SELL":
            broker.sell(sym)
        else:
            broker.buy(sym, qty, stop)
        journal.log("order", mode=mode, action=act,
                    symbol=sym, qty=qty, stop=stop)
    for note in notes:
        journal.log("decision", mode=mode, **note)
    journal.log("cycle", mode=mode, equity=equity,
                halt=halt, orders=len(orders))
    if state_path:
        state_path.write_text(json.dumps({
            "last_bar": last_bar, "peak": peak,
            "prev_equity": equity}))
    print(f"[{mode}] bar {last_bar} equity {equity:,.2f} "
          f"halt={halt} orders={orders}")
    if orders or halt:
        notify.send(f"[{mode}] orders={orders} halt={halt}")
    return orders


def build_analyst(cfg):
    if not cfg.use_claude:
        return None
    if os.getenv("ANTHROPIC_API_KEY"):
        return ClaudeAnalyst(cfg)
    print("No ANTHROPIC_API_KEY: using the offline reviewer.")
    return OfflineAnalyst()


def confirm_live(cfg, journal):
    if os.getenv("I_ACCEPT_THE_RISK") != "yes":
        sys.exit("Set I_ACCEPT_THE_RISK=yes for live mode.")
    have = journal.paper_days()
    if have < cfg.min_paper_days:
        sys.exit(f"Only {have} paper days logged; "
                 f"need {cfg.min_paper_days}.")
    if input("Type LIVE to trade real money: ") != "LIVE":
        sys.exit("Cancelled.")


def seconds_until(hour=16, minute=30):
    now = datetime.now(NY)
    when = now.replace(hour=hour, minute=minute,
                       second=0, microsecond=0)
    if when <= now:
        when += timedelta(days=1)
    while when.weekday() >= 5:      # skip Sat and Sun
        when += timedelta(days=1)
    return (when - now).total_seconds()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", action="store_true")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--loop", action="store_true")
    ap.add_argument("--live", action="store_true")
    args = ap.parse_args()
    cfg = load_config()
    journal = Journal()
    analyst = build_analyst(cfg)

    if args.sim:
        bars = fakedata.make_universe(cfg.symbols)
        broker = brokers.SimBroker(cfg)
        broker.set_prices({s: b["close"].iloc[-1]
                           for s, b in bars.items()})
        run_once(cfg, broker, analyst, bars, journal,
                 None, "sim")
        return
    if args.live:
        confirm_live(cfg, journal)
        cfg.live = True
    broker = brokers.AlpacaBroker(cfg)
    while True:
        try:
            bars = data.get_bars_alpaca(cfg.symbols)
            run_once(cfg, broker, analyst, bars, journal)
        except Exception as err:
            journal.log("error", message=str(err))
            print("ERROR:", err)
            notify.send(f"Bot error: {err}")
        if not args.loop:
            break
        time.sleep(seconds_until())


if __name__ == "__main__":
    main()
