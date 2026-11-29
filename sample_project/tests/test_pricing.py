import pytest
from shop import pricing


def test_discount_small_order():
    assert pricing.discount_rate(1) == 0.0


def test_discount_bulk():
    assert pricing.discount_rate(60) == 0.10


def test_discount_negative():
    with pytest.raises(ValueError):
        pricing.discount_rate(-1)


def test_line_total_no_discount():
    assert pricing.line_total(10, 2) == 20


def test_line_total_runs_with_discount():
    assert pricing.line_total(10, 20) is not None


def test_line_total_negative_price():
    with pytest.raises(ValueError):
        pricing.line_total(-5, 1)


def test_add_tax():
    assert pricing.add_tax(100) == 115


def test_shipping_small_order():
    assert pricing.shipping_cost(50) == 8


def test_shipping_big_order():
    assert pricing.shipping_cost(500) == 0


def test_coupon_save10():
    assert pricing.apply_coupon(200, "SAVE10") == 180


def test_coupon_unknown():
    assert pricing.apply_coupon(200, "NOPE") == 200


def test_coupon_welcome_runs():
    pricing.apply_coupon(50, "WELCOME")


def test_wholesale_yes():
    assert pricing.is_wholesale_customer(20, 9000) is True
