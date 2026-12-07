"""Set 2 - Retail Inventory Manager (Day 14: Collections, Iterators and Generics)."""
from __future__ import annotations

from collections import deque
from functools import total_ordering
from typing import Dict, Generic, List, Optional, TypeVar


@total_ordering
class Product:
    """Ordered by (category asc, stock desc, name asc) via total_ordering."""

    def __init__(self, sku: str, name: str, category: str, stock: int, price: float) -> None:
        if not sku or not sku.strip():
            raise ValueError("sku must be non-empty")
        if stock < 0:
            raise ValueError("stock cannot be negative")
        if price < 0:
            raise ValueError("price cannot be negative")
        self.sku = sku.strip().upper()
        self.name = name.strip()
        self.category = category.strip().lower()
        self.stock = stock
        self.price = price

    def _key(self) -> tuple:
        return (self.category, -self.stock, self.name.lower())

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Product):
            return NotImplemented
        return self._key() == other._key()

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, Product):
            return NotImplemented
        return self._key() < other._key()

    def __repr__(self) -> str:
        return (f"Product({self.sku}, {self.name!r}, {self.category!r}, "
                f"stock={self.stock}, price={self.price:.2f})")


class Supplier:
    def __init__(self, supplier_id: str, name: str) -> None:
        if not supplier_id or not supplier_id.strip():
            raise ValueError("supplier_id must be non-empty")
        self.supplier_id = supplier_id.strip().upper()
        self.name = name.strip()

    def __repr__(self) -> str:
        return f"Supplier({self.supplier_id}, {self.name!r})"


T = TypeVar("T")


class Repository(Generic[T]):
    """Generic in-memory repository used for Product and Supplier."""

    def __init__(self) -> None:
        self._items: Dict[str, T] = {}

    def add(self, key: str, item: T) -> None:
        key = key.strip().upper()
        if key in self._items:
            raise KeyError(f"duplicate key {key!r}")
        self._items[key] = item

    def get(self, key: str) -> Optional[T]:
        return self._items.get(key.strip().upper())

    def remove(self, key: str) -> T:
        try:
            return self._items.pop(key.strip().upper())
        except KeyError:
            raise KeyError(f"unknown key {key!r}") from None

    def all(self) -> List[T]:
        return list(self._items.values())

    def __len__(self) -> int:
        return len(self._items)


class Inventory:
    """Task 1: dict keyed by SKU + Task 3: deque activity log (last 10)."""

    def __init__(self) -> None:
        self.products: Dict[str, Product] = {}
        self.recent_activity: deque[str] = deque(maxlen=10)

    def _log(self, msg: str) -> None:
        self.recent_activity.append(msg)

    def add(self, product: Product) -> None:
        if product.sku in self.products:
            raise KeyError(f"duplicate SKU {product.sku!r}")
        self.products[product.sku] = product
        self._log(f"ADD {product.sku} stock={product.stock}")

    def update_stock(self, sku: str, delta: int) -> Product:
        sku = sku.strip().upper()
        if sku not in self.products:
            raise KeyError(f"unknown SKU {sku!r}")
        p = self.products[sku]
        if p.stock + delta < 0:
            raise ValueError(f"stock would go negative for {sku}")
        p.stock += delta
        self._log(f"STOCK {sku} {delta:+d} -> {p.stock}")
        return p

    def remove(self, sku: str) -> Product:
        sku = sku.strip().upper()
        if sku not in self.products:
            raise KeyError(f"unknown SKU {sku!r}")
        p = self.products.pop(sku)
        self._log(f"REMOVE {sku}")
        return p

    def low_stock(self, threshold: int = 5) -> List[Product]:
        return sorted(
            (p for p in self.products.values() if p.stock <= threshold),
            key=lambda p: (p.stock, p.sku),
        )


def sample_products() -> List[Product]:
    return [
        Product("SKU-101", "Basmati Rice 5kg", "grocery", 40, 649.00),
        Product("SKU-102", "Whole Wheat Atta 10kg", "grocery", 12, 495.00),
        Product("SKU-103", "Noise-Cancel Headphones", "electronics", 8, 4999.00),
        Product("SKU-104", "USB-C Cable 2m", "electronics", 8, 499.00),
        Product("SKU-105", "Cotton Bedsheet King", "home", 20, 1299.00),
        Product("SKU-106", "Ceramic Dinner Set", "home", 4, 2499.00),
        Product("SKU-107", "LED Bulb Pack of 4", "electronics", 50, 399.00),
        Product("SKU-108", "Organic Honey 500g", "grocery", 3, 349.00),
        Product("SKU-109", "Office Chair", "home", 6, 8999.00),
        Product("SKU-110", "Bluetooth Speaker", "electronics", 15, 2499.00),
        Product("SKU-111", "Toor Dal 1kg", "grocery", 25, 165.00),
        Product("SKU-112", "Table Lamp", "home", 6, 1199.00),
    ]


def main() -> None:
    inv = Inventory()
    for p in sample_products():
        inv.add(p)
    print(f"[Task 1] dict inventory loaded: {len(inv.products)} SKUs")
    print("  lookup SKU-103:", inv.products["SKU-103"])
    inv.update_stock("SKU-108", -2)   # sale
    inv.update_stock("SKU-103", 5)    # restock
    inv.update_stock("SKU-106", -1)
    inv.remove("SKU-109")
    print("  after add/update/remove: SKUs =", sorted(inv.products))
    print("  low-stock (<=5):", [(p.sku, p.stock) for p in inv.low_stock(5)])

    # Task 2: tuple-key sort + total_ordering on Product.
    by_tuple_key = sorted(inv.products.values(),
                           key=lambda p: (p.category, -p.stock, p.name.lower()))
    by_ordering = sorted(inv.products.values())
    assert by_tuple_key == by_ordering, "tuple key and total_ordering must agree"
    print("\n[Task 2] sorted by (category, stock desc, name):")
    for p in by_ordering:
        print(f"  {p.category:<11} stock={p.stock:3d} {p.name} ({p.sku})")
    print("  total_ordering check: min =", min(inv.products.values()).sku,
          "| max =", max(inv.products.values()).sku)

    # Task 3: deque activity log capped at 10.
    for i in range(8):  # overflow the log to prove maxlen
        inv.update_stock("SKU-107", -1)
    print(f"\n[Task 3] deque activity log (last {len(inv.recent_activity)} of maxlen=10):")
    for entry in inv.recent_activity:
        print("  " + entry)

    # Task 4: generic Repository[T] for Product and Supplier.
    prod_repo: Repository[Product] = Repository()
    sup_repo: Repository[Supplier] = Repository()
    for p in sample_products()[:3]:
        prod_repo.add(p.sku, p)
    sup_repo.add("SUP-01", Supplier("SUP-01", "FreshFarms Foods"))
    sup_repo.add("SUP-02", Supplier("SUP-02", "VoltEdge Electronics"))
    print(f"\n[Task 4] Repository[Product]: {len(prod_repo)} items; "
          f"Repository[Supplier]: {len(sup_repo)} items")
    print("  get SKU-101:", prod_repo.get("sku-101"))
    print("  all suppliers:", sup_repo.all())

    # Task 5: integer caching / is vs ==.
    a, b = 256, 256
    c, d = 1000, 1000
    print("\n[Task 5] is vs == (int caching):")
    print(f"  256: a == b -> {a == b}, a is b -> {a is b} (cached small int)")
    print(f"  1000: c == d -> {c == d}, c is d -> {c is d} (use == for values!)")

    # Edge cases.
    for fn, label in [
        (lambda: inv.add(Product("SKU-101", "Dupe", "grocery", 1, 10.0)), "dup SKU"),
        (lambda: inv.update_stock("SKU-108", -100), "negative stock"),
        (lambda: inv.remove("SKU-999"), "unknown SKU"),
        (lambda: Product("X", "Bad", "grocery", -1, 5.0), "negative stock ctor"),
    ]:
        try:
            fn()
            print(f"  ERROR: {label} accepted")
        except (KeyError, ValueError) as e:
            print(f"  edge OK ({label}): {e}")


if __name__ == "__main__":
    main()
