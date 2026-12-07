"""Set 3 - Course Waitlist (Day 14: Collections, Iterators and Generics)."""
from __future__ import annotations

import heapq
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import total_ordering
from typing import Iterator


@dataclass
class Learner:
    name: str
    course: str
    seniority_years: int  # higher = promoted first
    registered: datetime
    score: float  # 0..100
    completed_courses: frozenset = frozenset()

    def __post_init__(self) -> None:
        if not self.name or not self.name.strip():
            raise ValueError("name must be non-empty")
        if not self.course or not self.course.strip():
            raise ValueError("course must be non-empty")
        if self.seniority_years < 0:
            raise ValueError("seniority cannot be negative")
        if not 0 <= self.score <= 100:
            raise ValueError(f"score {self.score} out of range 0..100")


MANDATORY_PREREQS: frozenset = frozenset({"Python Basics", "SQL Basics"})


def build_sample_learners() -> list[Learner]:
    base = datetime(2026, 10, 1, 10, 0, 0)
    raw = [
        # (name, course, seniority, mins_after_base, score, completed)
        ("Asha", "Data Engineering", 5, 0, 88.0, {"Python Basics", "SQL Basics"}),
        ("Arjun", "Data Engineering", 2, 30, 91.0, {"Python Basics", "SQL Basics", "Linux"}),
        ("Meera", "Data Engineering", 5, 20, 84.0, {"Python Basics"}),  # missing SQL Basics
        ("Kabir", "ML Foundations", 4, 10, 90.0, {"Python Basics", "SQL Basics"}),
        ("Divya", "ML Foundations", 1, 40, 95.0, {"Python Basics", "SQL Basics"}),
        ("Rohan", "Data Engineering", 3, 50, 88.0, {"Python Basics", "SQL Basics"}),
        ("Sana", "ML Foundations", 4, 60, 82.0, {"Python Basics", "SQL Basics"}),
        ("Vikram", "Cloud Basics", 6, 15, 79.0, {"Python Basics", "SQL Basics"}),
        ("Neha", "Cloud Basics", 2, 25, 93.0, {"SQL Basics"}),  # missing Python Basics
        ("Farhan", "Data Engineering", 5, 5, 88.0, {"Python Basics", "SQL Basics"}),
        ("Ira", "ML Foundations", 3, 70, 90.0, {"Python Basics", "SQL Basics"}),
        ("Asha", "Data Engineering", 5, 120, 88.0, {"Python Basics", "SQL Basics"}),  # dup
        ("Kabir", "ML Foundations", 4, 130, 90.0, {"Python Basics", "SQL Basics"}),  # dup
        ("Zoya", "Cloud Basics", 1, 80, 85.0, {"Python Basics", "SQL Basics"}),
        ("Rohan", "Data Engineering", 3, 140, 88.0, {"Python Basics", "SQL Basics"}),  # dup
        ("Imran", "Cloud Basics", 6, 90, 79.0, {"Python Basics", "SQL Basics"}),  # seniority tie w/ Vikram
        ("Tara", "ML Foundations", 2, 100, 90.0, {"Python Basics", "SQL Basics"}),
        ("Dev", "Data Engineering", 0, 110, 97.0, {"Python Basics", "SQL Basics"}),
    ]
    out = []
    for name, course, sen, mins, score, done in raw:
        out.append(Learner(name, course, sen, base + timedelta(minutes=mins),
                           score, frozenset(done)))
    return out


# Task 2: dedupe (name, course), keep earliest registration.
def dedupe_learners(learners: list[Learner]) -> tuple[list[Learner], int]:
    seen: set[tuple[str, str]] = set()
    kept: list[Learner] = []
    removed = 0
    for L in sorted(learners, key=lambda x: x.registered):
        key = (L.name.strip().lower(), L.course.strip().lower())
        if key in seen:
            removed += 1
        else:
            seen.add(key)
            kept.append(L)
    return kept, removed


# Task 1: heapq waitlist - senior first, then earliest registration.
def promote_waitlist(learners: list[Learner], seats: int) -> tuple[list[Learner], list[Learner]]:
    heap: list[tuple[int, datetime, int, Learner]] = []
    for i, L in enumerate(learners):
        heapq.heappush(heap, (-L.seniority_years, L.registered, i, L))
    promoted = [heapq.heappop(heap)[3] for _ in range(min(seats, len(heap)))]
    remaining = [h[3] for h in sorted(heap)]
    return promoted, remaining


# Task 3: key-function sort vs total_ordering comparator style.
@total_ordering
class RankedLearner:
    """Comparator-style ordering: (course asc, score desc, name asc)."""

    def __init__(self, learner: Learner) -> None:
        self.learner = learner

    def _key(self) -> tuple:
        L = self.learner
        return (L.course.lower(), -L.score, L.name.lower())

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, RankedLearner):
            return NotImplemented
        return self._key() == other._key()

    def __lt__(self, other: object) -> bool:
        if not isinstance(other, RankedLearner):
            return NotImplemented
        return self._key() < other._key()


def sort_roster(learners: list[Learner]) -> list[Learner]:
    return sorted(learners, key=lambda L: (L.course.lower(), -L.score, L.name.lower()))


# Task 4: generator-based lazy batch iterator.
def batched_learners(learners: list[Learner], batch_size: int) -> Iterator[list[Learner]]:
    if batch_size <= 0:
        raise ValueError("batch_size must be positive")
    for i in range(0, len(learners), batch_size):
        yield learners[i:i + batch_size]


# Task 5: frozenset prerequisite check with set operations.
def check_eligibility(learner: Learner) -> tuple[bool, frozenset]:
    missing = MANDATORY_PREREQS - learner.completed_courses
    return MANDATORY_PREREQS.issubset(learner.completed_courses), missing


def main() -> None:
    learners = build_sample_learners()
    print(f"Loaded {len(learners)} registrations.")

    kept, removed = dedupe_learners(learners)
    print(f"\n[Task 2] set dedupe: unique={len(kept)} duplicates_removed={removed}")

    promoted, remaining = promote_waitlist(kept, seats=6)
    print("\n[Task 1] heapq promotion order (seniority desc, earliest first):")
    for i, L in enumerate(promoted, 1):
        print(f"  {i}. {L.name:<7} sen={L.seniority_years} reg={L.registered:%m-%d %H:%M} "
              f"[{L.course}] score={L.score}")
    print(f"  waitlisted: {[L.name for L in remaining]}")

    roster = sort_roster(promoted)
    via_ordering = [r.learner for r in sorted(RankedLearner(L) for L in promoted)]
    assert roster == via_ordering, "key sort and total_ordering must agree"
    print("\n[Task 3] final roster sorted by (course, score desc, name):")
    for L in roster:
        print(f"  {L.course:<17} score={L.score:5.1f} {L.name}")

    print("\n[Task 4] generator batches of 2 (lazy):")
    gen = batched_learners(roster, 2)
    print(f"  generator object: {gen} (nothing consumed yet)")
    for n, batch in enumerate(gen, 1):
        print(f"  batch {n}: {[L.name for L in batch]}")

    print(f"\n[Task 5] frozenset prereqs = {sorted(MANDATORY_PREREQS)}")
    for L in roster:
        ok, missing = check_eligibility(L)
        status = "ELIGIBLE" if ok else f"MISSING {sorted(missing)}"
        print(f"  {L.name:<7} [{L.course:<17}] {status} "
              f"(has={sorted(L.completed_courses)})")

    # Edge cases.
    try:
        Learner("Bad", "X", 1, datetime.now(), 150.0)
        print("  ERROR: bad score accepted")
    except ValueError as e:
        print(f"  edge OK (score): {e}")
    try:
        list(batched_learners(roster, 0))
        print("  ERROR: batch_size=0 accepted")
    except ValueError as e:
        print(f"  edge OK (batch): {e}")
    print("  edge OK (empty waitlist):", promote_waitlist([], 3) == ([], []))
    print("  edge OK (empty batches):", list(batched_learners([], 2)) == [])


if __name__ == "__main__":
    main()
