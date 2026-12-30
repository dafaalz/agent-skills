import sys
import unittest
sys.path.insert(0, "src")
from auth import handle_401

class TestIntegration(unittest.TestCase):
    def test_401_clears_session(self):
        res = handle_401({"user": "u1", "token": "tok"})
        self.assertTrue(res["session_cleared"])
