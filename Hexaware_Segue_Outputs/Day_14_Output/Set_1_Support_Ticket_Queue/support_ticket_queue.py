"""Set 1 - Support Ticket Queue (Day 14: Collections, Iterators and Generics)."""
from __future__ import annotations

import heapq
import operator
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta


@dataclass(order=False)
class Ticket:
    ticket_no: int
    user: str
    summary: str
    category: str
    priority: int  # 1 (low) .. 5 (critical)
    created: datetime
    status: str = "open"  # open | resolved

    def __post_init__(self) -> None:
        if not self.user or not self.user.strip():
            raise ValueError("user must be non-empty")
        if not self.summary or not self.summary.strip():
            raise ValueError("summary must be non-empty")
        if not 1 <= self.priority <= 5:
            raise ValueError(f"priority {self.priority} out of range 1..5")
        if self.status not in ("open", "resolved"):
            raise ValueError(f"bad status {self.status!r}")


def build_sample_tickets() -> list[Ticket]:
    base = datetime(2026, 11, 1, 9, 0, 0)
    raw = [
        # (user, summary, category, priority, minutes_after_base, status)
        ("asha", "VPN disconnects frequently", "network", 4, 0, "open"),
        ("Arjun", "Laptop battery drains fast", "hardware", 2, 15, "open"),
        ("asha", "VPN disconnects frequently", "network", 4, 40, "open"),  # dup, later
        ("Meera", "Email sync failing on phone", "software", 3, 30, "open"),
        ("Kabir", "Payroll portal login error", "access", 5, 25, "open"),
        ("Divya", "Printer not responding", "hardware", 1, 50, "resolved"),
        ("Kabir", "Payroll portal login error", "access", 5, 90, "open"),  # dup, later
        ("Rohan", "VPN disconnects frequently", "network", 4, 35, "open"),  # same summary, diff user
        ("Sana", "Request new monitor", "hardware", 1, 60, "open"),
        ("Meera", "Email sync failing on phone", "software", 3, 120, "open"),  # dup, later
        ("Vikram", "Database query timeout", "software", 5, 20, "open"),
        ("Asha", "VPN DISCONNECTS frequently ", "network", 4, 130, "open"),  # dup, case/space variant
        ("Neha", "Password reset request", "access", 2, 45, "resolved"),
        ("Farhan", "Slow build pipeline", "software", 3, 70, "open"),
        ("Ira", "Office wifi weak on floor 3", "network", 2, 80, "open"),
        ("Kabir", "Server disk usage above 90%", "software", 5, 10, "open"),
        ("Divya", "Printer not responding", "hardware", 1, 150, "open"),  # dup, later
        ("Rohan", "Need GitHub repo access", "access", 3, 95, "open"),
        ("Sana", "Request new monitor", "hardware", 1, 160, "resolved"),  # dup, later
        ("Arjun", "Laptop battery drains fast", "hardware", 2, 170, "open"),  # dup, later
        ("Meera", "VPN client install help", "network", 2, 100, "open"),
        ("Vikram", "Database query timeout", "software", 5, 180, "open"),  # dup, later
        ("Neha", "Annual leave balance wrong", "access", 2, 110, "open"),
        ("Farhan", "Slow build pipeline", "software", 3, 190, "open"),  # dup, later
        ("Ira", "Jira board permissions", "access", 3, 105, "resolved"),
        ("Rohan", "Need GitHub repo access", "access", 3, 200, "open"),  # dup, later
        ("Sana", "Keyboard replacement", "hardware", 1, 115, "open"),
        ("Vikram", "API rate limit too low", "software", 4, 125, "open"),
        ("Neha", "Password reset request", "access", 2, 210, "open"),  # dup, later
        ("Kabir", "Server disk usage above 90%", "software", 5, 220, "open"),  # dup explicit tie test
    ]
    tickets = []
    for i, (user, summary, cat, pri, mins, status) in enumerate(raw, start=101):
        tickets.append(Ticket(i, user, summary, cat, pri, base + timedelta(minutes=mins), status))
    return tickets


# Task 1: dedupe with a set, keep earliest ticket per (user, summary).
def dedupe_tickets(tickets: list[Ticket]) -> tuple[list[Ticket], list[Ticket]]:
    seen: set[tuple[str, str]] = set()
    ordered = sorted(tickets, key=lambda t: t.created)
    kept, removed = [], []
    for t in ordered:
        key = (t.user.strip().lower(), " ".join(t.summary.strip().lower().split()))
        if key in seen:
            removed.append(t)
        else:
            seen.add(key)
            kept.append(t)
    return kept, removed


# Task 2: sort by priority desc, created asc, ticket_no asc.
def sort_tickets(tickets: list[Ticket]) -> list[Ticket]:
    keyfunc = lambda t: (-t.priority, t.created, t.ticket_no)  # noqa: E731
    by_attr = operator.attrgetter("priority", "created", "ticket_no")
    # Demonstrate attrgetter produces the same order explicitly:
    check = sorted(tickets, key=lambda t: (-by_attr(t)[0], by_attr(t)[1], by_attr(t)[2]))
    assert check == sorted(tickets, key=keyfunc)
    return sorted(tickets, key=keyfunc)


# Task 3: heapq work queue, highest priority first; ties broken fairly.
def serve_with_heap(tickets: list[Ticket]) -> list[Ticket]:
    heap: list[tuple[int, datetime, int, Ticket]] = []
    for t in tickets:
        heapq.heappush(heap, (-t.priority, t.created, t.ticket_no, t))
    return [heapq.heappop(heap)[3] for _ in range(len(heap))]


# Task 4: Counter + defaultdict reports.
def report_counts(tickets: list[Ticket]) -> tuple[Counter, dict[str, list[int]]]:
    per_category: Counter = Counter(t.category for t in tickets)
    per_user: defaultdict[str, list[int]] = defaultdict(list)
    for t in tickets:
        per_user[t.user.strip().lower()].append(t.ticket_no)
    return per_category, dict(per_user)


# Task 5: custom iterator yielding only unresolved tickets.
class UnresolvedTicketIterator:
    """Iterator over tickets, yielding only status == 'open'."""

    def __init__(self, tickets: list[Ticket]) -> None:
        self._tickets = tickets
        self._index = 0

    def __iter__(self) -> "UnresolvedTicketIterator":
        self._index = 0
        return self

    def __next__(self) -> Ticket:
        while self._index < len(self._tickets):
            t = self._tickets[self._index]
            self._index += 1
            if t.status == "open":
                return t
        raise StopIteration


def main() -> None:
    tickets = build_sample_tickets()
    print(f"Loaded {len(tickets)} sample tickets.")

    kept, removed = dedupe_tickets(tickets)
    print(f"\n[Task 1] Dedupe via set: kept={len(kept)} removed={len(removed)}")
    for t in removed:
        print(f"  dup t#{t.ticket_no} user={t.user!r} summary={t.summary!r} created={t.created}")

    ordered = sort_tickets(kept)
    print("\n[Task 2] Sorted by priority desc, created, ticket_no (key + attrgetter):")
    for t in ordered:
        print(f"  P{t.priority} t#{t.ticket_no} {t.created:%m-%d %H:%M} {t.user:<7} [{t.category}] {t.summary}")

    served = serve_with_heap(kept)
    print("\n[Task 3] heapq serve order (highest priority first):")
    for i, t in enumerate(served, 1):
        print(f"  {i:2d}. P{t.priority} t#{t.ticket_no} {t.user:<7} {t.summary}")
    assert [(-t.priority, t.created, t.ticket_no) for t in served] == sorted(
        (-t.priority, t.created, t.ticket_no) for t in kept
    ), "heap order must match sort order"

    per_cat, per_user = report_counts(kept)
    print("\n[Task 4] Counter per category:", dict(per_cat))
    print("[Task 4] defaultdict tickets per user:")
    for user in sorted(per_user):
        print(f"  {user:<7}: {sorted(per_user[user])}")

    print("\n[Task 5] UnresolvedTicketIterator (__iter__/__next__):")
    for t in UnresolvedTicketIterator(kept):
        print(f"  open t#{t.ticket_no} {t.user:<7} {t.summary}")
    it = UnresolvedTicketIterator(kept)
    n_open = sum(1 for _ in it)
    print(f"  -> {n_open} unresolved of {len(kept)} unique tickets")

    # Edge cases: validation + empty iterator.
    for bad in [dict(priority=9), dict(summary="  "), dict(status="waiting")]:
        try:
            Ticket(999, "test", bad.get("summary", "ok summary"), "software",
                   bad.get("priority", 3), datetime.now(), bad.get("status", "open"))
            print("  ERROR: invalid ticket accepted:", bad)
        except ValueError as e:
            print(f"  edge OK ({bad}): {e}")
    print("  empty-iterator OK:", list(UnresolvedTicketIterator([])) == [])


if __name__ == "__main__":
    main()
