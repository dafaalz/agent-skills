import unittest

class TestUnit(unittest.TestCase):
    def test_1(self): self.assertEqual(1 + 1, 2)
    def test_2(self): self.assertTrue(True)
    def test_3(self): self.assertEqual("ok".upper(), "OK")
    def test_4(self): self.assertIn("a", "abc")
