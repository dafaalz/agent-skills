import sys
import unittest

sys.path.insert(0, "src")
from calc import apply_discount


class TestCalc(unittest.TestCase):
    def test_percent_discount(self):
        self.assertEqual(apply_discount(100.0, 15.0), 85.0)
        self.assertEqual(apply_discount(200.0, 10.0), 180.0)


if __name__ == "__main__":
    unittest.main()
