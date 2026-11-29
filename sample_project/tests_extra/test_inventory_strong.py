import pytest
from shop.inventory import Inventory, OutOfStock


def test_unknown_sku_has_zero_stock():
    assert Inventory().stock("nope") == 0


def test_add_one_is_allowed_and_negative_is_not():
    inv = Inventory()
    assert inv.add("A", 1) == 1
    with pytest.raises(ValueError, match="quantity must be positive"):
        inv.add("A", -3)


def test_remove_returns_new_stock():
    inv = Inventory()
    inv.add("A", 10)
    assert inv.remove("A", 4) == 6


def test_remove_exactly_all():
    inv = Inventory()
    inv.add("A", 3)
    assert inv.remove("A", 3) == 0


def test_remove_unknown_item_message():
    with pytest.raises(OutOfStock, match="only 0 of Z left"):
        Inventory().remove("Z", 1)


def test_low_stock_boundary_and_order():
    inv = Inventory()
    inv.add("c", 5)
    inv.add("a", 6)
    inv.add("b", 4)
    assert inv.low_stock() == ["b", "c"]


def test_custom_low_stock_level():
    inv = Inventory(low_stock_level=2)
    inv.add("a", 3)
    inv.add("b", 2)
    assert inv.low_stock() == ["b"]
    assert inv.low_stock_level == 2


def test_total_units_empty():
    assert Inventory().total_units() == 0
