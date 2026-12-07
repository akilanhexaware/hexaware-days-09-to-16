"""Reproduce support ticket #SUP-2041: double discount on coupon + loyalty.

Runs the exact bug scenario from the ticket against the BUGGY module and
the FIXED module side by side so the before/after behaviour is visible.
"""
import pricing
import pricing_buggy

SUBTOTAL = 1000.0
EXPECTED = SUBTOTAL - (SUBTOTAL * 0.10) - 50.0  # 1000 - 100 - 50 = 850


def run(module):
    module._applied_coupons.clear()
    return module.apply_discounts(SUBTOTAL, coupon="SAVE10", use_loyalty=True)


def main():
    buggy_total = run(pricing_buggy)
    fixed_total = run(pricing)
    print("Scenario: subtotal=1000.0, coupon=SAVE10 (10%%), loyalty=Rs.50")
    print("Expected total: %.2f" % EXPECTED)
    print("BUGGY  module total: %.2f  -> %s" % (
        buggy_total,
        "DEFECT REPRODUCED (discount applied twice)"
        if abs(buggy_total - 700.0) < 1e-9 else "unexpected value",
    ))
    print("FIXED  module total: %.2f  -> %s" % (
        fixed_total,
        "OK" if abs(fixed_total - EXPECTED) < 1e-9 else "STILL BROKEN",
    ))


if __name__ == "__main__":
    main()
