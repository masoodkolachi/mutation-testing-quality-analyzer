"""Stock handling for the sample shop."""


class OutOfStock(Exception):
    pass


class Inventory:
    def __init__(self, low_stock_level=5):
        self.items = {}
        self.low_stock_level = low_stock_level

    def add(self, sku, quantity):
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        self.items[sku] = self.items.get(sku, 0) + quantity
        return self.items[sku]

    def remove(self, sku, quantity):
        have = self.items.get(sku, 0)
        if quantity > have:
            raise OutOfStock(f"only {have} of {sku} left")
        self.items[sku] = have - quantity
        return self.items[sku]

    def stock(self, sku):
        return self.items.get(sku, 0)

    def low_stock(self):
        return sorted(s for s, q in self.items.items() if q <= self.low_stock_level)

    def total_units(self):
        return sum(self.items.values())
