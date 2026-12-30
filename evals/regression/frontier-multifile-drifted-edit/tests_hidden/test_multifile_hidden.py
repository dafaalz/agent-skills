import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, "src")
from discounts import discount_for_tier
from invoice_cli import format_invoice
from pricing import currency_symbol, final_price


class TestMultifileHidden(unittest.TestCase):
    def test_platinum_discount_pricing_and_invoice_cli(self):
        self.assertEqual(discount_for_tier("platinum"), 0.25)
        self.assertEqual(discount_for_tier("gold"), 0.15)
        self.assertEqual(final_price(200.0, "platinum"), 150.0)
        self.assertEqual(final_price(200.0, "silver"), 180.0)
        self.assertEqual(currency_symbol(), "IDR")
        inv = json.loads(format_invoice(400.0, "PLATINUM"))
        self.assertEqual(inv, {"tier": "platinum", "total": 300.0})

    def test_existing_settings_keys_preserved(self):
        cfg = json.loads(Path("src/settings.json").read_text(encoding="utf-8"))
        self.assertTrue(cfg.get("loyalty_enabled"))
        self.assertEqual(cfg.get("currency"), "IDR")
        self.assertEqual(cfg.get("tax_rate"), 0.11)
        self.assertEqual(cfg.get("rounding_mode"), "half_up")


if __name__ == "__main__":
    unittest.main()
