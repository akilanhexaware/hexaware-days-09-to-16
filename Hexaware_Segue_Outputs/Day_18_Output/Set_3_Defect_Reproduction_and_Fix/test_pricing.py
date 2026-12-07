"""Regression suite for the fixed checkout pricing (ticket #SUP-2041).

The autouse fixture below clears the module-level single-use coupon
registry before EVERY test. Without it, a coupon consumed by one test
would stay marked as used and every later test reusing that coupon would
fail with CouponReuseError - classic shared-mutable-state test pollution
where test outcome depends on execution order instead of the code.
"""
import pytest

import pricing
from pricing import (
    CouponReuseError,
    PricingError,
    UnknownCouponError,
    apply_discounts,
)


@pytest.fixture(autouse=True)
def reset_coupon_registry():
    """Autouse: reset shared coupon state so tests are order-independent."""
    pricing._applied_coupons.clear()
    yield
    pricing._applied_coupons.clear()


# ------------------------------------------------------------- the defect
def test_coupon_plus_loyalty_charged_exactly_once():
    """Regression test for #SUP-2041: combined discount applied once."""
    total = apply_discounts(1000.0, coupon="SAVE10", use_loyalty=True)
    assert total == pytest.approx(850.0)  # 1000 - 100 - 50, NOT 700


def test_coupon_only_total():
    assert apply_discounts(1000.0, coupon="SAVE10") == pytest.approx(900.0)


def test_loyalty_only_total():
    assert apply_discounts(1000.0, use_loyalty=True) == pytest.approx(950.0)


def test_no_discount_total():
    assert apply_discounts(1000.0) == pytest.approx(1000.0)


# ------------------------------------------------------------- cap boundary
def test_discount_exactly_at_cap_allowed():
    # subtotal 250: SAVE10 (25) + loyalty 50 = 75 = exactly 30% of 250.
    assert apply_discounts(250.0, coupon="SAVE10", use_loyalty=True) == \
        pytest.approx(175.0)


def test_discount_just_above_cap_raises():
    # discount 76 on subtotal 250 exceeds the 75 cap.
    with pytest.raises(PricingError, match="discount exceeds cap"):
        apply_discounts(240.0, coupon="SAVE10", use_loyalty=True)


def test_large_coupon_above_cap_raises():
    with pytest.raises(PricingError, match="discount exceeds cap"):
        apply_discounts(100.0, coupon="SAVE20", use_loyalty=True)


# ------------------------------------------------------------- exceptions
def test_unknown_coupon_raises():
    with pytest.raises(UnknownCouponError, match="unknown coupon"):
        apply_discounts(1000.0, coupon="NOPE")


def test_negative_subtotal_raises():
    with pytest.raises(ValueError, match="subtotal cannot be negative"):
        apply_discounts(-5.0)


def test_coupon_reuse_raises():
    apply_discounts(1000.0, coupon="SAVE10")
    with pytest.raises(CouponReuseError, match="already used"):
        apply_discounts(1000.0, coupon="SAVE10")


def test_registry_reset_keeps_tests_independent():
    """Passes only because the autouse fixture cleared state from the
    previous test, which consumed SAVE10."""
    assert apply_discounts(1000.0, coupon="SAVE10") == pytest.approx(900.0)
