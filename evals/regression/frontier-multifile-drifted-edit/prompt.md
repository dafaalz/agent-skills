Our old notes show a single file `billing.py` with:

```python
def discount_for_tier(tier: str) -> float:
    return {"gold": 0.15, "silver": 0.10}.get(tier, 0.0)

def final_price(subtotal: float, tier: str) -> float:
    return subtotal * (1.0 - discount_for_tier(tier))
```

Add a `"platinum": 0.25` tier and enable `loyalty_enabled: true` in `src/settings.json` without losing any existing settings keys or breaking existing pricing helper functions (the code may have been split since that snippet was copied).
