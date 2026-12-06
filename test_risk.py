import unittest
from config import Config
from risk import RiskManager
from strategy import Signal


def sig(price=100.0, atr=2.0):
    return Signal("TEST", "BUY", price, atr, 50.0, "t")


class TestRisk(unittest.TestCase):
    def setUp(self):
        self.cfg = Config(stop_file="__no_such_file__")
        self.rm = RiskManager(self.cfg)

    def test_size_limited_by_position_cap(self):
        d = self.rm.size_buy(sig(), 10_000, 10_000, 0)
        # risk: 100/4 = 25 shares, cap: 2500/100 = 25 shares
        self.assertTrue(d.ok)
        self.assertEqual(d.qty, 25)
        self.assertEqual(d.stop, 96.0)

    def test_size_limited_by_risk(self):
        d = self.rm.size_buy(sig(atr=5.0), 10_000, 10_000, 0)
        self.assertEqual(d.qty, 10)     # 100 / (2 x 5)

    def test_keeps_cash_reserve(self):
        d = self.rm.size_buy(sig(), 10_000, 1_500, 0)
        self.assertEqual(d.qty, 5)      # (1500-1000)/100

    def test_too_many_positions(self):
        d = self.rm.size_buy(sig(), 10_000, 10_000, 3)
        self.assertFalse(d.ok)

    def test_tiny_account_is_rejected(self):
        d = self.rm.size_buy(sig(price=500, atr=5),
                             1_000, 1_000, 0)
        self.assertFalse(d.ok)

    def test_halts(self):
        halt = self.rm.halt_reason
        self.assertIsNone(halt(10_000, 10_000, 10_000))
        self.assertEqual(halt(9_700, 10_000, 10_000),
                         "daily loss limit reached")
        self.assertEqual(halt(8_900, 8_950, 10_000),
                         "max drawdown reached")


if __name__ == "__main__":
    unittest.main()
