import unittest
import pandas as pd
from config import Config
from strategy import make_signal


def bars_from(closes):
    c = pd.Series(closes, dtype=float)
    return pd.DataFrame({"open": c, "high": c + 1,
                         "low": c - 1, "close": c})


class TestStrategy(unittest.TestCase):
    def setUp(self):
        self.cfg = Config()

    def test_not_enough_data(self):
        s = make_signal("X", bars_from([1] * 10), self.cfg, False)
        self.assertEqual(s.action, "HOLD")

    def test_fresh_cross_gives_buy(self):
        # a steady rise has RSI near 100, so switch that
        # filter off here and test only the crossover rule
        cfg = Config(rsi_max_buy=101)
        down = [100 - i * 0.5 for i in range(80)]
        up = [60 + i * 2.0 for i in range(25)]
        data = down + up
        hits = [i for i in range(60, len(data))
                if make_signal("X", bars_from(data[:i + 1]),
                               cfg, False).action == "BUY"]
        self.assertTrue(hits, "expected at least one BUY")

    def test_rsi_filter_blocks_overheated_buys(self):
        down = [100 - i * 0.5 for i in range(80)]
        up = [60 + i * 2.0 for i in range(25)]
        strict = Config(rsi_max_buy=1)
        data = down + up
        for i in range(60, len(data)):
            s = make_signal("X", bars_from(data[:i + 1]),
                            strict, False)
            self.assertNotEqual(s.action, "BUY")

    def test_downtrend_while_holding_sells(self):
        up = [50 + i * 1.0 for i in range(60)]
        down = [110 - i * 3.0 for i in range(40)]
        s = make_signal("X", bars_from(up + down), self.cfg, True)
        self.assertEqual(s.action, "SELL")

    def test_never_buys_in_steady_downtrend(self):
        data = [200 - i * 0.7 for i in range(150)]
        for i in range(60, len(data)):
            s = make_signal("X", bars_from(data[:i]),
                            self.cfg, False)
            self.assertNotEqual(s.action, "BUY")


if __name__ == "__main__":
    unittest.main()
