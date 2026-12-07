"""Checkout pricing - ORIGINAL BUGGY VERSION (kept for before/after evidence).

Bug (support ticket #SUP-2041): when a coupon AND a loyalty reward are used
together, the combined discount is subtracted TWICE, so the customer is
under-charged. Coupon-only and loyalty-only orders are correct, which is why
the bug survived the original test suite.

Do NOT import this module in the fixed test suite; it exists only so the
defect can be reproduced. The fixed implementation lives in pricing.py.
"""

LOYALTY_REWARD = 50.0
MAX_DISCOUNT_FRACTION = 0.30  # discount cap: at most 30% of the subtotal

COUPONS = {"SAVE10": 0.10, "SAVE20": 0.20}

_applied_coupons = set()  # shared state: single-use coupon registry


class PricingError(Exception):
    """Base error for pricing failures."""


class UnknownCouponError(PricingError):
    """Raised for a coupon code that does not exist."""


class CouponReuseError(PricingError):
    """Raised when a single-use coupon is applied twice."""


def apply_discounts(subtotal, coupon=None, use_loyalty=False):
    """Return the order total. BUGGY: double-subtracts when both discounts
    are combined."""
    if subtotal < 0:
        raise ValueError("subtotal cannot be negative")
    if coupon is not None and coupon not in COUPONS:
        raise UnknownCouponError("unknown coupon: %s" % coupon)
    if coupon is not None:
        if coupon in _applied_coupons:
            raise CouponReuseError("coupon already used: %s" % coupon)
        _applied_coupons.add(coupon)

    discount = 0.0
    if coupon is not None:
        discount += subtotal * COUPONS[coupon]
    if use_loyalty:
        discount += LOYALTY_REWARD
    if discount > MAX_DISCOUNT_FRACTION * subtotal:
        raise PricingError("discount exceeds cap")
    total = subtotal - discount
    if coupon is not None and use_loyalty:
        total -= discount  # BUG: combined discount applied a second time
    return total
