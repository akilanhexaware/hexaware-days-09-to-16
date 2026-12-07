"""Day 15 - Set 2: Fee and Discount Engine.

Covers: callable class DiscountRule (__call__), chaining with reduce,
procedural -> lambda/comprehension refactor, bound methods & constructor
references as callables, closure late-binding fix.
"""
from __future__ import annotations

import functools
from dataclasses import dataclass
from typing import Callable


# --------------------------- 1. callable class DiscountRule
class DiscountRule:
    """A configurable discount: callable so it can be chained/passed around."""

    def __init__(self, name: str, kind: str, pct: float):
        if pct < 0 or pct > 100:
            raise ValueError("pct must be within 0..100")
        if kind not in {"early_bird", "sibling", "scholarship"}:
            raise ValueError(f"unknown kind {kind!r}")
        self.name = name
        self.kind = kind
        self.pct = pct

    def __call__(self, fee: float) -> float:
        if fee < 0:
            raise ValueError("fee must be >= 0")
        return round(fee * (1 - self.pct / 100), 2)

    def __repr__(self) -> str:  # pragma: no cover - display helper
        return f"DiscountRule({self.name!r}, {self.pct}%)"


EARLY_BIRD = DiscountRule("Early-bird 10%", "early_bird", 10)
SIBLING = DiscountRule("Sibling 5%", "sibling", 5)
SCHOLARSHIP = DiscountRule("Scholarship 15%", "scholarship", 15)


# --------------------------- 2. chain with functools.reduce
def apply_chain(fee: float, rules: list[DiscountRule]) -> tuple[float, list[str]]:
    """Apply discounts left-to-right; record the order of application."""
    order_log: list[str] = []

    def step(current: float, rule: DiscountRule) -> float:
        order_log.append(rule.name)
        return rule(current)

    final = functools.reduce(step, rules, fee)
    return final, order_log


# ----------- 3. procedural function + lambda/comprehension refactor
def total_fee_procedural(records: list[dict]) -> float:
    """Supplied procedural version: loops + ifs (kept for comparison)."""
    total = 0.0
    for r in records:
        if r["enrolled"]:
            f = r["fee"]
            if r["scholarship_pct"]:
                f = f * (1 - r["scholarship_pct"] / 100)
            total = total + f
    return round(total, 2)


# Refactored: same behaviour, lambdas + comprehension, no statements loop.
apply_scholarship = lambda r: (  # noqa: E731 - intentional per assignment
    r["fee"] * (1 - r["scholarship_pct"] / 100) if r["scholarship_pct"] else r["fee"]
)
total_fee_refactored: Callable[[list[dict]], float] = lambda records: round(
    sum(apply_scholarship(r) for r in records if r["enrolled"]), 2
)


# ----------- 4. bound methods + constructor refs as callables
@dataclass
class Student:
    name: str
    fee: float
    grade: str

    def discounted(self, rule: DiscountRule) -> float:
        return rule(self.fee)

    def label(self) -> str:
        return f"{self.name} ({self.grade}): {self.fee:.2f}"


class FeeBoard:
    """Helper whose BOUND methods are passed as callables below."""

    def key_discounted(self, s: Student) -> float:
        return s.discounted(SCHOLARSHIP)

    def render(self, s: Student) -> str:
        return s.label()


def demo_callables() -> None:
    students = [
        Student("Asha", 50000.0, "A"),
        Student("Ravi", 42000.0, "B"),
        Student("Meera", 61000.0, "A"),
    ]
    board = FeeBoard()
    # bound methods as callables: board.key_discounted / board.render
    by_fee = sorted(students, key=board.key_discounted)
    print("sorted by scholarship-discounted fee (key=bound method):",
          [(s.name, s.discounted(SCHOLARSHIP)) for s in by_fee])
    print("labels via map(bound method):", list(map(board.render, students)))
    # constructor reference as callable: rebuild from tuples via map()
    rows = [("Dev", 38000.0, "C"), ("Ira", 55000.0, "B")]
    rebuilt = list(map(lambda t: Student(*t), rows))
    make_student: Callable[..., Student] = Student  # constructor as callable
    print("constructor ref:", make_student("Zoe", 47000.0, "A"))
    print("rebuilt:", rebuilt)
    # dispatch table of callables
    dispatch: dict[str, Callable[[float], float]] = {
        "early": EARLY_BIRD, "sibling": SIBLING, "scholar": SCHOLARSHIP,
    }
    print("dispatch['early'](10000) =", dispatch["early"](10000.0))


# ----------- 5. closure late-binding problem + fix
def late_binding_demo() -> None:
    buggy = [lambda: i * 10 for i in range(3)]       # all close over same `i`
    fixed = [lambda i=i: i * 10 for i in range(3)]   # default-arg bind per iter
    print("buggy lambdas:", [f() for f in buggy], "(all see final i=2)")
    print("fixed lambdas:", [f() for f in fixed])
    assert [f() for f in buggy] == [20, 20, 20]
    assert [f() for f in fixed] == [0, 10, 20]
    print("Explanation: loop lambdas capture the VARIABLE i, not its value; "
          "all three read i after the loop (i==2). Binding i as a default "
          "argument snapshots the per-iteration value.")


SAMPLE_RECORDS = [
    {"name": "Asha", "fee": 50000.0, "enrolled": True, "scholarship_pct": 15},
    {"name": "Ravi", "fee": 42000.0, "enrolled": True, "scholarship_pct": 0},
    {"name": "Dev", "fee": 38000.0, "enrolled": False, "scholarship_pct": 50},
    {"name": "Ira", "fee": 55000.0, "enrolled": True, "scholarship_pct": 10},
    {"name": "Zoe", "fee": 47000.0, "enrolled": True, "scholarship_pct": 0},
]


def run_tests() -> None:
    # callable class
    assert EARLY_BIRD(10000.0) == 9000.0
    assert SIBLING(10000.0) == 9500.0
    assert SCHOLARSHIP(20000.0) == 17000.0
    try:
        DiscountRule("bad", "early_bird", 150)
        raise AssertionError("expected ValueError")
    except ValueError:
        pass
    try:
        DiscountRule("bad", "nope", 5)
        raise AssertionError("expected ValueError")
    except ValueError:
        pass
    try:
        EARLY_BIRD(-1)
        raise AssertionError("expected ValueError")
    except ValueError:
        pass
    # chaining + order verification
    final, log = apply_chain(100000.0, [EARLY_BIRD, SIBLING, SCHOLARSHIP])
    assert log == ["Early-bird 10%", "Sibling 5%", "Scholarship 15%"], log
    assert final == round(100000 * 0.9 * 0.95 * 0.85, 2)
    rev_final, rev_log = apply_chain(100000.0, [SCHOLARSHIP, SIBLING, EARLY_BIRD])
    assert rev_log[0] == "Scholarship 15%"
    # NOTE: percentage discounts commute mathematically here, so totals match;
    # the log proves the application ORDER differs as configured.
    assert rev_final == final
    # refactor equivalence incl. edge cases
    assert total_fee_procedural(SAMPLE_RECORDS) == \
        total_fee_refactored(SAMPLE_RECORDS)
    assert total_fee_procedural([]) == total_fee_refactored([]) == 0.0
    unenrolled = [{"name": "X", "fee": 999.0, "enrolled": False,
                   "scholarship_pct": 100}]
    assert total_fee_procedural(unenrolled) == total_fee_refactored(unenrolled) == 0.0
    full = [{"name": "Y", "fee": 1000.0, "enrolled": True, "scholarship_pct": 100}]
    assert total_fee_procedural(full) == total_fee_refactored(full) == 0.0
    # bound methods / constructors
    s = Student("T", 10000.0, "A")
    assert s.discounted(EARLY_BIRD) == 9000.0
    assert Student("A", 1.0, "Z") is not None  # constructor callable smoke
    ranked = sorted([Student("B", 9.0, "C"), Student("A", 5.0, "C")],
                    key=lambda st: st.fee)
    assert [x.name for x in ranked] == ["A", "B"]
    print("All Set-2 assertions passed.")


def main() -> None:
    print("=== Set 2: Fee and Discount Engine ===")
    run_tests()
    final, log = apply_chain(100000.0, [EARLY_BIRD, SIBLING, SCHOLARSHIP])
    print(f"chain {' -> '.join(log)} : 100000.00 -> {final:.2f}")
    print("procedural total:", total_fee_procedural(SAMPLE_RECORDS))
    print("refactored total:", total_fee_refactored(SAMPLE_RECORDS),
          "(identical behaviour)")
    demo_callables()
    late_binding_demo()


if __name__ == "__main__":
    main()
