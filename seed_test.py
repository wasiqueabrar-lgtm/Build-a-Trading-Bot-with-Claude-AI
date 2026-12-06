"""seed_test.py - same rules, many different fake worlds.

Shows why ONE backtest proves almost nothing.
"""
import fakedata
from backtest import run_backtest
from config import load_config

cfg = load_config()
print(f"{'seed':>4} {'return%':>8} {'buy&hold%':>10} "
      f"{'maxDD%':>7} {'trades':>6}")
for seed in range(1, 9):
    bars = fakedata.make_universe(cfg.symbols, seed=seed)
    r, _ = run_backtest(bars, cfg)
    print(f"{seed:>4} {r['return_pct']:>8} "
          f"{r['buy_hold_pct']:>10} "
          f"{r['max_drawdown_pct']:>7} {r['trades']:>6}")
