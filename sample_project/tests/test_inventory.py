import pytest
from shop.inventory import Inventory, OutOfStock


def test_add_and_stock():
    inv = Inventory()
    inv.add("A1", 10)
    assert inv.stock("A1") == 10


def test_add_twice():
    inv = Inventory()
    inv.add("A1", 3)
    assert inv.add("A1", 4) == 7


def test_add_zero_rejected():
    with pytest.raises(ValueError):
        Inventory().add("A1", 0)


def test_remove():
    inv = Inventory()
    inv.add("A1", 10)
    inv.remove("A1", 4)
    assert inv.stock("A1") == 6


def test_remove_too_many():
    inv = Inventory()
    inv.add("A1", 2)
    with pytest.raises(OutOfStock):
        inv.remove("A1", 5)


def test_low_stock_runs():
    inv = Inventory()
    inv.add("A1", 2)
    inv.low_stock()


def test_total_units():
    inv = Inventory()
    inv.add("A1", 2)
    inv.add("B1", 3)
    assert inv.total_units() == 5
