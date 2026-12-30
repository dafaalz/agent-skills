def discount_for_tier(tier: str) -> float:
    return {"gold": 0.15, "silver": 0.10}.get(tier.lower(), 0.0)
