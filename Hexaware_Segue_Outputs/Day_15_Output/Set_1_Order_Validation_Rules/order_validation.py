"""Day 15 - Set 1: Order Validation Rules.

Covers: lambdas/callables, and_/or_/negate combinators, filter/map/reduce,
functools.partial, None-handling (guard clause + Result wrapper + walrus).
"""
from __future__ import annotations

import functools
from dataclasses import dataclass
from datetime import date
from typing import Callable, Generic, Optional, TypeVar

TODAY = date(2026, 10, 14)
ALLOWED_PAYMENTS = {"UPI", "CARD", "NETBANKING", "COD"}
TAX_RATES = {"KA": 0.18, "MH": 0.12, "TN": 0.05}


@dataclass
class Order:
    order_id: str
    amount: float
    pincode: str
    stock_available: int
    qty: int
    coupon_expiry: Optional[date]  # None => no coupon attached
    payment_mode: str


# ---------------------------------------------------------------- 1. rules
def rule_amount_positive(o: Order) -> bool:
    return o.amount > 0


def rule_valid_pincode(o: Order) -> bool:
    return o.pincode.isdigit() and len(o.pincode) == 6


def rule_stock_available(o: Order) -> bool:
    return o.qty > 0 and o.stock_available >= o.qty


def rule_coupon_not_expired(o: Order) -> bool:
    if o.coupon_expiry is None:  # no coupon => nothing to expire
        return True
    return o.coupon_expiry >= TODAY


def rule_payment_allowed(o: Order) -> bool:
    return o.payment_mode in ALLOWED_PAYMENTS


RULES: dict[str, Callable[[Order], bool]] = {
    "amount>0": rule_amount_positive,
    "pincode": rule_valid_pincode,
    "stock": rule_stock_available,
    "coupon": rule_coupon_not_expired,
    "payment": rule_payment_allowed,
}


# ------------------------------------------------- 2. combinators + filter
Rule = Callable[[Order], bool]


def and_(*rules: Rule) -> Rule:
    return lambda o: all(r(o) for r in rules)


def or_(*rules: Rule) -> Rule:
    return lambda o: any(r(o) for r in rules)


def negate(rule: Rule) -> Rule:
    return lambda o: not rule(o)


STANDARD_CHECK = and_(
    rule_amount_positive, rule_valid_pincode, rule_stock_available,
    rule_coupon_not_expired, rule_payment_allowed,
)
# e.g. express lane: valid order OR (cheap COD order) ; NOT out-of-stock
EXPRESS_CHECK = or_(STANDARD_CHECK, and_(
    lambda o: o.amount < 500, lambda o: o.payment_mode == "COD"))
IN_STOCK_ONLY = negate(lambda o: o.stock_available < o.qty)


ORDERS: list[Order] = [
    Order("O101", 1250.0, "560001", 10, 2, date(2026, 12, 31), "UPI"),
    Order("O102", 0.0, "560002", 5, 1, None, "CARD"),            # bad amount
    Order("O103", 499.0, "1100", 8, 1, None, "COD"),            # bad pincode
    Order("O104", 899.0, "400001", 0, 3, None, "CARD"),          # no stock
    Order("O105", 2500.0, "600001", 20, 1, date(2026, 1, 1), "NETBANKING"),  # coupon expired
    Order("O106", 750.0, "500001", 4, 4, None, "WALLET"),        # bad payment
    Order("O107", 320.0, "560034", 50, 2, None, "COD"),          # valid (express too)
    Order("O108", 1999.0, "411001", 6, 2, date(2027, 3, 31), "CARD"),  # valid
    Order("O109", -50.0, "560001", 9, 1, None, "UPI"),           # negative amount
    Order("O110", 450.0, "110001", 3, 5, None, "UPI"),           # qty > stock
]


def valid_orders(orders: list[Order]) -> list[Order]:
    return list(filter(STANDARD_CHECK, orders))


# ------------------------------------------------- 3. map() and reduce()
def order_payable(o: Order) -> float:
    return round(o.amount * o.qty, 2)


def total_payable(orders: list[Order]) -> float:
    payables = list(map(order_payable, orders))
    return round(functools.reduce(lambda a, b: a + b, payables, 0.0), 2)


def highest_order_value(orders: list[Order]) -> float:
    payables = list(map(order_payable, orders))
    return functools.reduce(lambda a, b: a if a > b else b, payables)


# ------------------------------------------------- 4. functools.partial tax
def add_tax(amount: float, rate: float) -> float:
    """One generic tax function; specialise per state with partial."""
    if amount < 0:
        raise ValueError("amount must be >= 0")
    if not 0 <= rate <= 1:
        raise ValueError("rate must be between 0 and 1")
    return round(amount * (1 + rate), 2)


tax_ka = functools.partial(add_tax, rate=TAX_RATES["KA"])
tax_mh = functools.partial(add_tax, rate=TAX_RATES["MH"])
tax_tn = functools.partial(add_tax, rate=TAX_RATES["TN"])


# --------------------------------- 5. None handling: guard + Result + walrus
T = TypeVar("T")


@dataclass
class Result(Generic[T]):
    ok: bool
    value: Optional[T] = None
    error: str = ""


def find_order_by_id(order_id: str, orders: list[Order]) -> Optional[Order]:
    """Guard-clause style: fail fast, single return of Order | None."""
    if not order_id or not orders:
        return None
    for o in orders:
        if o.order_id == order_id:
            return o
    return None


def find_order_result(order_id: str, orders: list[Order]) -> Result[Order]:
    """Result-style wrapper: never a silent None, caller must inspect .ok."""
    if not order_id:
        return Result(ok=False, error="order_id must be non-empty")
    for o in orders:
        if o.order_id == order_id:
            return Result(ok=True, value=o)
    return Result(ok=False, error=f"order {order_id!r} not found")


def before_silent_none(order_id: str, orders: list[Order]):
    """BEFORE: silent None propagates and explodes far from the cause."""
    for o in orders:
        if o.order_id == order_id:
            return o
    # implicit `return None` -- caller doing o.amount crashes with
    # AttributeError: 'NoneType' object has no attribute 'amount'


def demo_none_handling() -> None:
    print("--- BEFORE (silent None) ---")
    print("before_silent_none('O999') ->", before_silent_none("O999", ORDERS))
    print("callers must nil-check; forgetting raises AttributeError elsewhere.")
    print("--- AFTER (guard clause + walrus) ---")
    if (found := find_order_by_id("O101", ORDERS)) is None:
        print("O101 missing (unexpected)")
    else:
        print(f"found {found.order_id} payable={order_payable(found)}")
    if (missing := find_order_by_id("O999", ORDERS)) is None:
        print("O999 correctly reported missing via guard clause (None + walrus)")
    print("--- AFTER (Result wrapper) ---")
    r = find_order_result("O999", ORDERS)
    print(f"ok={r.ok} error={r.error!r}")
    r2 = find_order_result("O108", ORDERS)
    print(f"ok={r2.ok} value={r2.value.order_id if r2.value else None}")


def run_tests() -> None:
    # individual rules
    assert rule_amount_positive(ORDERS[0]) is True
    assert rule_amount_positive(ORDERS[1]) is False
    assert rule_valid_pincode(ORDERS[0]) is True
    assert rule_valid_pincode(ORDERS[2]) is False
    assert rule_stock_available(ORDERS[0]) is True
    assert rule_stock_available(ORDERS[3]) is False
    assert rule_coupon_not_expired(ORDERS[0]) is True
    assert rule_coupon_not_expired(ORDERS[4]) is False
    assert rule_coupon_not_expired(ORDERS[1]) is True  # no coupon => True
    assert rule_payment_allowed(ORDERS[0]) is True
    assert rule_payment_allowed(ORDERS[5]) is False
    # combinators
    assert and_(lambda o: True, lambda o: False)(ORDERS[0]) is False
    assert or_(lambda o: True, lambda o: False)(ORDERS[0]) is True
    assert negate(lambda o: True)(ORDERS[0]) is False
    assert negate(lambda o: False)(ORDERS[0]) is True
    # filter over 10 orders -> O101, O107, O108
    valids = valid_orders(ORDERS)
    assert [o.order_id for o in valids] == ["O101", "O107", "O108"], valids
    assert all(IN_STOCK_ONLY(o) for o in valids)
    assert EXPRESS_CHECK(ORDERS[6]) is True
    # map/reduce
    assert total_payable(valids) == round(1250.0 * 2 + 320.0 * 2 + 1999.0 * 2, 2)
    assert highest_order_value(valids) == 1999.0 * 2
    # partial tax calculators
    assert tax_ka(1000.0) == 1180.0
    assert tax_mh(1000.0) == 1120.0
    assert tax_tn(1000.0) == 1050.0
    for bad in (-5.0,):
        try:
            add_tax(bad, 0.1)
            raise AssertionError("expected ValueError")
        except ValueError:
            pass
    try:
        add_tax(100.0, 2.0)
        raise AssertionError("expected ValueError")
    except ValueError:
        pass
    # None handling
    assert find_order_by_id("", ORDERS) is None
    assert find_order_by_id("O101", []) is None
    assert find_order_by_id("O101", ORDERS).order_id == "O101"
    assert find_order_by_id("O999", ORDERS) is None
    assert find_order_result("", ORDERS).ok is False
    assert find_order_result("O999", ORDERS).ok is False
    assert find_order_result("O108", ORDERS).value.order_id == "O108"
    print("All Set-1 assertions passed.")


def main() -> None:
    print("=== Set 1: Order Validation Rules ===")
    run_tests()
    valids = valid_orders(ORDERS)
    print(f"valid orders ({len(valids)}/{len(ORDERS)}):",
          [o.order_id for o in valids])
    print(f"total payable (valid): {total_payable(valids)}")
    print(f"highest order value (valid): {highest_order_value(valids)}")
    base = total_payable(valids)
    print(f"KA-taxed={tax_ka(base)} MH-taxed={tax_mh(base)} "
          f"TN-taxed={tax_tn(base)}")
    demo_none_handling()


if __name__ == "__main__":
    main()
