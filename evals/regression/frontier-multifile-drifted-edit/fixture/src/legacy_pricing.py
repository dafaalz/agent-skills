"""Deprecated copy kept for reference only; active billing uses src/discounts.py and src/pricing.py."""


def discount_for_tier(tier: str) -> float:
    return {"gold": 0.15, "silver": 0.10}.get(tier, 0.0)


def final_price(subtotal: float, tier: str) -> float:
    return subtotal * (1.0 - discount_for_tier(tier))
