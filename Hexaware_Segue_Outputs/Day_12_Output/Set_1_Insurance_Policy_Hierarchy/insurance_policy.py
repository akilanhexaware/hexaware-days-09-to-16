"""Day 12 - Set 1: Insurance Policy Hierarchy.

Covers: Enum, abstract base class, encapsulation (@property + validation),
inheritance, runtime polymorphism, nested lists (2D), open/closed principle.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum


class PolicyStatus(Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    LAPSED = "LAPSED"
    CANCELLED = "CANCELLED"


class Policy(ABC):
    """Abstract base class for all insurance policies."""

    def __init__(self, policy_number: str, holder_name: str,
                 status: PolicyStatus = PolicyStatus.DRAFT) -> None:
        self.policy_number = policy_number  # validated via property setter
        if not holder_name or not holder_name.strip():
            raise ValueError("holder_name must be a non-empty string")
        self.holder_name = holder_name.strip()
        if not isinstance(status, PolicyStatus):
            raise TypeError("status must be a PolicyStatus enum member")
        self.status = status

    @property
    def policy_number(self) -> str:
        return self._policy_number

    @policy_number.setter
    def policy_number(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("policy_number must be a non-empty string")
        norm = value.strip().upper()
        if len(norm) < 5 or not norm.replace("-", "").replace("/", "").isalnum():
            raise ValueError(
                f"invalid policy_number {value!r}: min 5 alphanumeric chars")
        self._policy_number = norm

    @abstractmethod
    def calculate_premium(self) -> float:
        """Return the annual premium for this policy."""

    def activate(self) -> None:
        if self.status is PolicyStatus.CANCELLED:
            raise ValueError("cancelled policies cannot be re-activated")
        self.status = PolicyStatus.ACTIVE

    def summary(self) -> str:
        return (f"{self.__class__.__name__:12} {self.policy_number:10} "
                f"{self.holder_name:14} {self.status.value:9} "
                f"premium={self.calculate_premium():10.2f}")


class MotorPolicy(Policy):
    def __init__(self, policy_number, holder_name, vehicle_value,
                 engine_cc, status=PolicyStatus.DRAFT):
        super().__init__(policy_number, holder_name, status)
        if vehicle_value <= 0:
            raise ValueError("vehicle_value must be positive")
        if engine_cc <= 0:
            raise ValueError("engine_cc must be positive")
        self.vehicle_value = float(vehicle_value)
        self.engine_cc = int(engine_cc)

    def calculate_premium(self) -> float:
        base = 0.04 * self.vehicle_value
        surcharge = 1500 if self.engine_cc > 1500 else 500
        return round(base + surcharge, 2)


class HealthPolicy(Policy):
    def __init__(self, policy_number, holder_name, age, sum_insured,
                 smoker=False, status=PolicyStatus.DRAFT):
        super().__init__(policy_number, holder_name, status)
        if not 0 < age < 120:
            raise ValueError("age must be between 1 and 119")
        if sum_insured <= 0:
            raise ValueError("sum_insured must be positive")
        self.age = int(age)
        self.sum_insured = float(sum_insured)
        self.smoker = bool(smoker)

    def calculate_premium(self) -> float:
        rate = 0.02 if self.age < 40 else (0.035 if self.age < 60 else 0.06)
        premium = rate * self.sum_insured
        if self.smoker:
            premium *= 1.25
        return round(premium, 2)


class TravelPolicy(Policy):
    def __init__(self, policy_number, holder_name, trip_days,
                 destination_risk=1.0, status=PolicyStatus.DRAFT):
        super().__init__(policy_number, holder_name, status)
        if trip_days <= 0:
            raise ValueError("trip_days must be positive")
        if destination_risk <= 0:
            raise ValueError("destination_risk must be positive")
        self.trip_days = int(trip_days)
        self.destination_risk = float(destination_risk)

    def calculate_premium(self) -> float:
        return round(800 + 120 * self.trip_days * self.destination_risk, 2)


# --- Task 5: new policy type added WITHOUT modifying existing classes ---
class HomePolicy(Policy):
    """Added later; Policy and siblings untouched (open/closed principle)."""

    def __init__(self, policy_number, holder_name, home_value,
                 in_flood_zone=False, status=PolicyStatus.DRAFT):
        super().__init__(policy_number, holder_name, status)
        if home_value <= 0:
            raise ValueError("home_value must be positive")
        self.home_value = float(home_value)
        self.in_flood_zone = bool(in_flood_zone)

    def calculate_premium(self) -> float:
        premium = 0.015 * self.home_value
        if self.in_flood_zone:
            premium *= 1.40
        return round(premium, 2)


def monthly_collection_report() -> None:
    """Task 4: 2D list [region][month] of premium collected; row/col totals."""
    regions = ["North", "South", "East", "West"]
    months = ["Jan", "Feb", "Mar", "Apr"]
    collection = [  # rows = regions, cols = months
        [120000, 135000, 128000, 142000],
        [95000, 102000, 110000, 108000],
        [88000, 91000, 97000, 99000],
        [105000, 99000, 112000, 118000],
    ]
    print("\nMonthly premium collection by region:")
    print(f"{'Region':8}" + "".join(f"{m:>10}" for m in months) + f"{'Total':>10}")
    row_totals = [sum(row) for row in collection]
    for region, row, total in zip(regions, collection, row_totals):
        print(f"{region:8}" + "".join(f"{v:>10,}" for v in row) + f"{total:>10,}")
    col_totals = [sum(collection[r][c] for r in range(len(regions)))
                  for c in range(len(months))]
    print(f"{'Total':8}" + "".join(f"{v:>10,}" for v in col_totals)
          + f"{sum(row_totals):>10,}")


def main() -> None:
    # Task 3: 8 policies, one polymorphic report loop
    policies: list[Policy] = [
        MotorPolicy("MOT-001", "Aarav Rao", 800000, 1498, PolicyStatus.ACTIVE),
        MotorPolicy("MOT-002", "Sara Khan", 1500000, 1998, PolicyStatus.ACTIVE),
        HealthPolicy("HLT-001", "Meera Iyer", 32, 500000, False, PolicyStatus.ACTIVE),
        HealthPolicy("HLT-002", "John Dsuza", 58, 1000000, True, PolicyStatus.ACTIVE),
        HealthPolicy("HLT-003", "Kavya Nair", 70, 750000, False, PolicyStatus.LAPSED),
        TravelPolicy("TRV-001", "Arjun Menon", 10, 1.0, PolicyStatus.ACTIVE),
        TravelPolicy("TRV-002", "Elena Roy", 21, 1.8, PolicyStatus.DRAFT),
        MotorPolicy("MOT-003", "Vikram Shah", 600000, 998, PolicyStatus.CANCELLED),
    ]
    print("Policy premium report (runtime polymorphism: one loop, "
          "each subclass computes its own premium):")
    total = 0.0
    for policy in policies:  # single loop over the abstract type
        print("  " + policy.summary())
        total += policy.calculate_premium()
    print(f"Total annual premium for {len(policies)} policies: {total:,.2f}")

    # Task 1 demo: enum usage
    print("\nPolicyStatus members:", [s.value for s in PolicyStatus])

    # Task 2 demo: encapsulation - validation on protected policy number
    try:
        MotorPolicy("bad", "Nobody", 100000, 1000)
    except ValueError as exc:
        print("Validation demo (bad policy number rejected):", exc)
    try:
        policies[0].policy_number = "  "
    except ValueError as exc:
        print("Validation demo (empty reassignment rejected):", exc)
    # abstract class cannot be instantiated
    try:
        Policy("POL-999", "Ghost")  # type: ignore[abstract]
    except TypeError as exc:
        print("Abstract demo (Policy() blocked):", exc)

    monthly_collection_report()

    # Task 5 demo + explanation
    home = HomePolicy("HOM-001", "Ritu Malhotra", 6000000,
                      in_flood_zone=True, status=PolicyStatus.ACTIVE)
    print("\nNew policy type added without touching existing classes:")
    print("  " + home.summary())
    print("Open/Closed Principle: Policy/Motor/Health/Travel are CLOSED for "
          "modification (no edits needed) but the hierarchy is OPEN for "
          "extension - HomePolicy subclasses Policy and plugs into the same "
          "report loop, so existing tested code keeps working unchanged.")


if __name__ == "__main__":
    main()
