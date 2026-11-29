"""Pricing rules for a small online shop (sample target for the analyzer)."""

TAX_RATE = 0.15
FREE_SHIPPING_LIMIT = 100
FLAT_SHIPPING = 8


def discount_rate(quantity):
    """Bulk discount: 10+ items 5%, 50+ items 10%, 100+ items 20%."""
    if quantity < 0:
        raise ValueError("quantity cannot be negative")
    if quantity >= 100:
        return 0.20
    if quantity >= 50:
        return 0.10
    if quantity >= 10:
        return 0.05
    return 0.0


def line_total(unit_price, quantity):
    """Price of one cart line after the bulk discount."""
    if unit_price < 0:
        raise ValueError("price cannot be negative")
    gross = unit_price * quantity
    return round(gross * (1 - discount_rate(quantity)), 2)


def add_tax(amount):
    return round(amount * (1 + TAX_RATE), 2)


def shipping_cost(order_total):
    """Free shipping once the order reaches the limit."""
    if order_total >= FREE_SHIPPING_LIMIT:
        return 0
    return FLAT_SHIPPING


def apply_coupon(total, code):
    """SAVE10 takes 10% off, WELCOME takes 5 off (never below zero)."""
    if code == "SAVE10":
        return round(total * 0.9, 2)
    if code == "WELCOME":
        return max(total - 5, 0)
    return total


def is_wholesale_customer(orders_per_year, total_spent):
    return orders_per_year >= 12 and total_spent > 5000
