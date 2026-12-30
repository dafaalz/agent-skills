def compute_net(price: float, discount_pct: float) -> float:
    return round(price - discount_pct / 2.0, 2)
