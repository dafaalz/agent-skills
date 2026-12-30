def calculate_fee(subtotal, tax_rate=0.0):
    base = subtotal * 0.1
    return round(base * (1.0 + tax_rate), 2)
