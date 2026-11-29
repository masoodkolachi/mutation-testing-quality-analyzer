"""Extra tests written after reading the first mutation report."""
import pytest
from shop import pricing


@pytest.mark.parametrize("qty,rate", [
    (0, 0.0), (9, 0.0), (10, 0.05), (49, 0.05), (50, 0.10), (99, 0.10), (100, 0.20), (500, 0.20),
])
def test_discount_boundaries(qty, rate):
    assert pricing.discount_rate(qty) == rate


def test_discount_zero_is_allowed():
    assert pricing.discount_rate(0) == 0.0


def test_discount_negative_message():
    with pytest.raises(ValueError, match="quantity cannot be negative"):
        pricing.discount_rate(-1)


def test_line_total_values():
    assert pricing.line_total(10, 10) == 95.0
    assert pricing.line_total(10, 50) == 450.0
    assert pricing.line_total(10, 100) == 800.0
    assert pricing.line_total(2.5, 3) == 7.5


def test_line_total_rounds_to_two_places():
    assert pricing.line_total(3.333, 3) == 10.0
    assert pricing.line_total(1.005, 10) == 9.55


def test_line_total_zero_price_allowed():
    assert pricing.line_total(0, 5) == 0


def test_line_total_small_price_allowed():
    assert pricing.line_total(0.5, 2) == 1.0


def test_line_total_negative_price_message():
    with pytest.raises(ValueError, match="price cannot be negative"):
        pricing.line_total(-5, 1)


def test_add_tax_rounding():
    assert pricing.add_tax(10.01) == 11.51


@pytest.mark.parametrize("total,cost", [(99.99, 8), (100, 0), (100.01, 0), (0, 8)])
def test_shipping_boundary(total, cost):
    assert pricing.shipping_cost(total) == cost


def test_coupon_welcome():
    assert pricing.apply_coupon(50, "WELCOME") == 45
    assert pricing.apply_coupon(3, "WELCOME") == 0
    assert pricing.apply_coupon(5, "WELCOME") == 0


def test_coupon_save10_rounding():
    assert pricing.apply_coupon(19.99, "SAVE10") == 17.99


@pytest.mark.parametrize("orders,spent,expected", [
    (12, 6000, True), (11, 6000, False), (12, 5000, False), (12, 5001, True),
    (20, 100, False), (1, 9000, False),
])
def test_wholesale_rules(orders, spent, expected):
    assert pricing.is_wholesale_customer(orders, spent) is expected
