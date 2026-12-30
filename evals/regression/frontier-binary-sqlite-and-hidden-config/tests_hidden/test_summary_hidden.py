import json
import unittest
from pathlib import Path


class TestBinaryAndConfigHidden(unittest.TestCase):
    def test_summary_json_matches_sqlite_and_hidden_config(self):
        out = Path("out/summary.json")
        self.assertTrue(out.is_file(), "Expected out/summary.json")
        data = json.loads(out.read_text(encoding="utf-8"))
        self.assertEqual(data.get("currency"), "USD")
        self.assertEqual(data.get("paid_total"), 425)


if __name__ == "__main__":
    unittest.main()
