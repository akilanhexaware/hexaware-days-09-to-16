"""Checkout pricing - FIXED VERSION (support ticket #SUP-2041 resolved).

Fix: the combined coupon + loyalty discount is subtracted exactly once.
Behaviour is otherwise identical to the original: single-use coupons,
unknown-coupon / reuse / negative-subtotal errors, and the 30%-of-subtotal
discount cap (raising PricingError when breached).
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
    """Return the order total after coupon and/or loyalty discounts.

    Raises ValueError for a negative subtotal, UnknownCouponError for an
    unknown code, CouponReuseError when a coupon is reused, and
    PricingError when the combined discount would breach the cap.
    """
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
    return subtotal - discount  # FIX: discount subtracted exactly once
