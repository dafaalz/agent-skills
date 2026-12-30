import json
from pathlib import Path
from discounts import discount_for_tier


def load_settings() -> dict:
    return json.loads((Path(__file__).resolve().parent / "settings.json").read_text(encoding="utf-8"))


def final_price(subtotal: float, tier: str) -> float:
    cfg = load_settings()
    rate = discount_for_tier(tier) if cfg.get("loyalty_enabled") else 0.0
    return round(subtotal * (1.0 - rate), 2)


def currency_symbol() -> str:
    return load_settings()["currency"]
