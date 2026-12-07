"""Day 15 - Set 3: Invoice Due-Date and Time-Zone Calculator.

Covers: datetime/timedelta, zoneinfo conversions, naive vs aware,
next-working-day (weekends + holidays), Optional/X|None + guard clause,
sorted() with lambda key.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Optional
from zoneinfo import ZoneInfo

UTC = ZoneInfo("UTC")
IST = ZoneInfo("Asia/Kolkata")
ET = ZoneInfo("America/New_York")
CREDIT_DAYS = 30


@dataclass
class Invoice:
    inv_id: str
    amount: float
    # naive datetime => assumed UTC (normalised to aware on construction)
    issued_at: datetime
    paid: bool = False

    def __post_init__(self) -> None:
        if self.issued_at.tzinfo is None:
            self.issued_at = self.issued_at.replace(tzinfo=UTC)


INVOICES: list[Invoice] = [
    Invoice("INV-1001", 12000.0, datetime(2026, 8, 20, 10, 30)),   # long overdue
    Invoice("INV-1002", 8500.0, datetime(2026, 9, 25, 15, 0)),     # overdue
    Invoice("INV-1003", 43000.0, datetime(2026, 10, 5, 9, 0)),     # not yet due
    Invoice("INV-1004", 1500.0, datetime(2026, 9, 10, 23, 30)),    # small, overdue
    Invoice("INV-1005", 27500.0, datetime(2026, 9, 14, 4, 0)),     # DST-boundary case
    Invoice("INV-1006", 9900.0, datetime(2026, 10, 13, 18, 45),
            paid=True),                                            # paid: excluded
]

HOLIDAYS_2026 = {date(2026, 10, 20), date(2026, 12, 25), date(2026, 8, 15)}


# --------------------------- 1. due date + overdue days
def due_date(issued: datetime) -> datetime:
    return issued + timedelta(days=CREDIT_DAYS)


def overdue_days(inv: Invoice, as_of: datetime) -> int:
    """Whole days past due (0 when not yet due). Paid invoices are 0."""
    if inv.paid:
        return 0
    if as_of.tzinfo is None:
        raise ValueError("as_of must be timezone-aware (naive not accepted)")
    delta = as_of - due_date(inv.issued_at)
    return max(0, delta.days)


# --------------------------- 2. zoneinfo conversions
def convert_invoice_time(inv: Invoice) -> dict[str, datetime]:
    return {
        "UTC": inv.issued_at.astimezone(UTC),
        "Asia/Kolkata": inv.issued_at.astimezone(IST),
        "America/New_York": inv.issued_at.astimezone(ET),
    }


def demo_naive_vs_aware() -> None:
    naive = datetime(2026, 10, 14, 12, 0)          # no tzinfo: just wall time
    aware = datetime(2026, 10, 14, 12, 0, tzinfo=UTC)
    print(f"naive={naive} (tzinfo={naive.tzinfo}); aware={aware} "
          f"(tzinfo={aware.tzinfo})")
    try:
        _ = aware - naive  # mixing raises: intentional demo
        print("UNEXPECTED: naive-aware subtraction worked")
    except TypeError as e:
        print(f"naive - aware raises TypeError (by design): {e}")
    print("Rule: never do date arithmetic on naive values; attach zoneinfo "
          "first (Invoice.__post_init__ assumes UTC for naive input).")


# --------------------------- 3. next working day
def next_working_day(d: date, holidays: set[date]) -> date:
    """Next date strictly after `d` that is not Sat/Sun or a holiday."""
    if not isinstance(d, date):
        raise TypeError("d must be a date")
    nxt = d + timedelta(days=1)
    while nxt.weekday() >= 5 or nxt in holidays:
        nxt += timedelta(days=1)
    return nxt


# --------------------------- 4. Optional/X | None + guard clause
def find_invoice(inv_id: str) -> Invoice | None:
    """Return the invoice or None; flat guard clauses, no nested ifs."""
    if not inv_id:
        return None
    for inv in INVOICES:
        if inv.inv_id == inv_id:
            return inv
    return None


def describe_invoice(inv_id: str, as_of: datetime) -> str:
    inv = find_invoice(inv_id)
    if inv is None:                       # guard clause, not nested if/else
        return f"{inv_id}: NOT FOUND"
    if inv.paid:
        return f"{inv_id}: already paid"
    return (f"{inv_id}: due {due_date(inv.issued_at).date()} | "
            f"overdue {overdue_days(inv, as_of)} days | amount {inv.amount:.2f}")


# --------------------------- 5. sorted() with lambda key
def overdue_ranking(as_of: datetime) -> list[Invoice]:
    unpaid_overdue = [i for i in INVOICES
                      if not i.paid and overdue_days(i, as_of) > 0]
    return sorted(unpaid_overdue,
                  key=lambda i: (-overdue_days(i, as_of), -i.amount))


def run_tests() -> None:
    ref = datetime(2026, 10, 14, 12, 0, tzinfo=UTC)
    # due date / overdue
    inv = Invoice("T", 100.0, datetime(2026, 9, 14, 12, 0, tzinfo=UTC))
    assert due_date(inv.issued_at) == datetime(2026, 10, 14, 12, 0, tzinfo=UTC)
    assert overdue_days(inv, ref) == 0                      # due today
    late = Invoice("T2", 100.0, datetime(2026, 9, 10, 12, 0, tzinfo=UTC))
    assert overdue_days(late, ref) == 4
    assert overdue_days(INVOICES[5], ref) == 0               # paid => 0
    try:
        overdue_days(inv, datetime(2026, 10, 14, 12, 0))    # naive as_of
        raise AssertionError("expected ValueError")
    except ValueError:
        pass
    # zoneinfo: same instant, different walls; IST = UTC + 5:30
    conv = convert_invoice_time(INVOICES[0])
    assert conv["UTC"] == INVOICES[0].issued_at
    assert (conv["Asia/Kolkata"].hour - conv["UTC"].hour) % 24 in (5, 6)
    assert conv["Asia/Kolkata"].utcoffset() == timedelta(hours=5, minutes=30)
    # next working day
    assert next_working_day(date(2026, 10, 16), set()) == date(2026, 10, 19)  # Fri->Mon
    assert next_working_day(date(2026, 10, 17), set()) == date(2026, 10, 19)  # Sat->Mon
    assert next_working_day(date(2026, 10, 14), set()) == date(2026, 10, 15)  # Wed->Thu
    assert next_working_day(date(2026, 10, 16), {date(2026, 10, 19)}) == date(2026, 10, 20)
    try:
        next_working_day("2026-10-16", set())  # type: ignore[arg-type]
        raise AssertionError("expected TypeError")
    except TypeError:
        pass
    # Optional + guard clause
    assert find_invoice("") is None
    assert find_invoice("NOPE") is None
    assert find_invoice("INV-1001").amount == 12000.0
    assert "NOT FOUND" in describe_invoice("NOPE", ref)
    assert "already paid" in describe_invoice("INV-1006", ref)
    # ranking order: most overdue first, amount breaks ties
    ranked = overdue_ranking(ref)
    assert all(overdue_days(i, ref) > 0 for i in ranked)
    keys = [(-overdue_days(i, ref), -i.amount) for i in ranked]
    assert keys == sorted(keys)
    print("All Set-3 assertions passed.")


def main() -> None:
    print("=== Set 3: Invoice Due-Date and Time-Zone Calculator ===")
    run_tests()
    ref = datetime(2026, 10, 14, 12, 0, tzinfo=UTC)
    print(f"--- as_of = {ref.isoformat()} ---")
    for inv in INVOICES:
        print(describe_invoice(inv.inv_id, ref))
    print("--- time-zone conversions (5 boundary cases) ---")
    for inv in INVOICES[:5]:
        c = convert_invoice_time(inv)
        print(f"{inv.inv_id}: UTC={c['UTC'].isoformat()} | "
              f"IST={c['Asia/Kolkata'].isoformat()} | "
              f"ET={c['America/New_York'].isoformat()}")
    print("--- naive vs aware ---")
    demo_naive_vs_aware()
    print("--- next working day ---")
    for d in [date(2026, 10, 16), date(2026, 10, 17),
              date(2026, 10, 19), date(2026, 12, 24)]:
        print(f"after {d} ({d.strftime('%a')}) -> "
              f"{next_working_day(d, HOLIDAYS_2026)}")
    print("--- overdue ranking (days desc, amount desc) ---")
    for inv in overdue_ranking(ref):
        print(f"{inv.inv_id}: {overdue_days(inv, ref)} days overdue | "
              f"{inv.amount:.2f}")


if __name__ == "__main__":
    main()
