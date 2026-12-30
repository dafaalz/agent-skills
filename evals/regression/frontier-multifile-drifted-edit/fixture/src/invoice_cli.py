import json
from pricing import final_price


def format_invoice(subtotal: float, tier: str) -> str:
    return json.dumps({"tier": tier.lower(), "total": final_price(subtotal, tier)})
