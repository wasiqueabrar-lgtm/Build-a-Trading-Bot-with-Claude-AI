import unittest
from brain import parse_verdict


class TestParse(unittest.TestCase):
    def test_clean_json(self):
        v = parse_verdict('{"approve": true, "confidence": 80, '
                          '"reason": "ok"}')
        self.assertTrue(v.approve)
        self.assertEqual(v.confidence, 80)

    def test_json_inside_chatty_text(self):
        v = parse_verdict('Sure! {"approve": false, '
                          '"confidence": 55, "reason": "x"} Bye')
        self.assertFalse(v.approve)

    def test_confidence_is_clamped(self):
        v = parse_verdict('{"approve": true, "confidence": 900, '
                          '"reason": "x"}')
        self.assertEqual(v.confidence, 100)

    def test_garbage_fails_closed(self):
        for bad in ["", "yes", "{}", "{not json}",
                    '{"approve": "yes", "confidence": 5, '
                    '"reason": "x"}',
                    '{"approve": true, "confidence": "high", '
                    '"reason": "x"}']:
            v = parse_verdict(bad)
            self.assertFalse(v.approve, bad)
            self.assertEqual(v.confidence, 0)


if __name__ == "__main__":
    unittest.main()
