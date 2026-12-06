import unittest
import pandas as pd
from indicators import sma, rsi, atr


class TestIndicators(unittest.TestCase):
    def test_sma(self):
        s = pd.Series([1, 2, 3, 4, 5], dtype=float)
        out = sma(s, 3)
        self.assertEqual(out.iloc[-1], 4.0)
        self.assertTrue(pd.isna(out.iloc[0]))

    def test_rsi_range(self):
        s = pd.Series([10, 11, 10, 12, 11, 13, 12, 14] * 5,
                      dtype=float)
        out = rsi(s).dropna()
        self.assertTrue(((out >= 0) & (out <= 100)).all())

    def test_rsi_all_gains_is_100(self):
        s = pd.Series(range(1, 40), dtype=float)
        self.assertEqual(rsi(s).iloc[-1], 100.0)

    def test_atr_positive(self):
        df = pd.DataFrame({
            "high": [11, 12, 13, 12, 14],
            "low": [9, 10, 11, 10, 12],
            "close": [10, 11, 12, 11, 13]}, dtype=float)
        self.assertGreater(atr(df, 3).iloc[-1], 0)


if __name__ == "__main__":
    unittest.main()
