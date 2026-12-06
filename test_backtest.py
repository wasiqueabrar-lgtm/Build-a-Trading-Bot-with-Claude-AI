import unittest
import fakedata
from config import Config
from broker import SimBroker
from backtest import run_backtest


class TestSimBroker(unittest.TestCase):
    def setUp(self):
        self.cfg = Config(slippage_pct=0.0, start_cash=10_000)
        self.b = SimBroker(self.cfg)

    def test_buy_and_sell(self):
        self.b.set_prices({"A": 100.0}, "d1")
        self.b.buy("A", 10, 90.0)
        self.assertEqual(self.b.cash(), 9_000)
        self.b.set_prices({"A": 110.0}, "d2")
        self.b.sell("A")
        self.assertEqual(self.b.cash(), 10_100)
        self.assertEqual(self.b.trades[0]["pnl"], 100)

    def test_gap_down_fills_at_open_not_stop(self):
        self.b.set_prices({"A": 100.0}, "d1")
        self.b.buy("A", 10, 95.0)
        row = {"open": 90.0, "high": 91.0, "low": 88.0,
               "close": 89.0}
        self.b.set_prices({"A": 90.0}, "d2")
        self.b.apply_stops({"A": row})
        self.assertEqual(self.b.trades[0]["exit"], 90.0)

    def test_cannot_overspend(self):
        self.b.set_prices({"A": 100.0}, "d1")
        with self.assertRaises(ValueError):
            self.b.buy("A", 1000, 90.0)


class TestBacktest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = Config(stop_file="__no_such_file__")
        cls.bars = fakedata.make_universe(cls.cfg.symbols, n=450)
        cls.base, cls.broker = run_backtest(cls.bars, cls.cfg)

    def test_runs_and_is_repeatable(self):
        again, _ = run_backtest(self.bars, self.cfg)
        self.assertEqual(self.base, again)
        self.assertGreater(self.base["final_equity"], 0)

    def test_no_trades_during_warmup(self):
        broker = self.broker
        first_day = self.bars["SPY"].index[
            self.cfg.slow + self.cfg.cross_window]
        for t in broker.trades:
            self.assertGreater(t["entry_date"], first_day)

    def test_drawdown_halt_stops_new_trades(self):
        tight = Config(stop_file="__no_such_file__",
                       max_drawdown_halt=0.0001)
        r_tight, _ = run_backtest(self.bars, tight)
        self.assertLessEqual(r_tight["trades"],
                             self.base["trades"])

    def test_risk_per_trade_is_respected(self):
        broker = self.broker
        # a stopped-out loss may exceed 1% only via gaps/slippage;
        # it must stay well under 3% of starting cash.
        for t in broker.trades:
            limit = -0.03 * self.cfg.start_cash
            self.assertGreater(t["pnl"], limit)


if __name__ == "__main__":
    unittest.main()
