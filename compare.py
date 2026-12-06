"""compare.py - change ONE setting, average over 8 fake worlds."""
from dataclasses import replace
import fakedata
from backtest import run_backtest
from config import load_config

base = load_config()
variants = {
    "baseline": base,
    "5x higher slippage": replace(base, slippage_pct=0.0025),
    "risk 2% per trade": replace(base, risk_per_trade=0.02),
    "faster averages 10/30": replace(base, fast=10, slow=30),
}
worlds = [fakedata.make_universe(base.symbols, n=450, seed=s)
          for s in range(1, 9)]

print(f"{'setting':<22}{'return%':>9}{'maxDD%':>8}{'trades':>8}")
for name, cfg in variants.items():
    rows = [run_backtest(w, cfg)[0] for w in worlds]
    n = len(rows)
    ret = sum(r["return_pct"] for r in rows) / n
    dd = sum(r["max_drawdown_pct"] for r in rows) / n
    trades = sum(r["trades"] for r in rows) / n
    print(f"{name:<22}{ret:>9.1f}{dd:>8.1f}{trades:>8.1f}")
