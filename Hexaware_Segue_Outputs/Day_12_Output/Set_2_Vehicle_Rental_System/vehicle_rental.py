"""Day 12 - Set 2: Vehicle Rental System.

Covers: Enum, ABC, encapsulation (__ private + @property), composition
(Rental HAS-A Vehicle and Customer), polymorphism, god-class refactor,
composition vs inheritance note.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum


class VehicleType(Enum):
    CAR = "CAR"
    BIKE = "BIKE"
    VAN = "VAN"


class Vehicle(ABC):
    def __init__(self, registration_no: str, mileage_km: float) -> None:
        self.registration_no = registration_no
        self.mileage_km = mileage_km

    @property
    def registration_no(self) -> str:
        return self.__registration_no

    @registration_no.setter
    def registration_no(self, value: str) -> None:
        if not isinstance(value, str) or not value.strip():
            raise ValueError("registration_no must be a non-empty string")
        norm = value.strip().upper()
        if len(norm) < 4:
            raise ValueError("registration_no too short")
        self.__registration_no = norm

    @property
    def mileage_km(self) -> float:
        return self.__mileage_km

    @mileage_km.setter
    def mileage_km(self, value: float) -> None:
        if value < 0:
            raise ValueError("mileage_km cannot be negative")
        self.__mileage_km = float(value)

    @abstractmethod
    def daily_rate(self) -> float:
        """Base rental price per day."""

    @abstractmethod
    def late_fee(self, days_late: int) -> float:
        """Extra charge when the vehicle is returned late."""

    def vehicle_type(self) -> VehicleType:  # pragma: no cover - overridden
        raise NotImplementedError


class Car(Vehicle):
    def __init__(self, registration_no, mileage_km, seats=5):
        super().__init__(registration_no, mileage_km)
        if seats <= 0:
            raise ValueError("seats must be positive")
        self.seats = int(seats)

    def daily_rate(self) -> float:
        return 2500.0

    def late_fee(self, days_late: int) -> float:
        if days_late < 0:
            raise ValueError("days_late cannot be negative")
        return round(800.0 * max(0, days_late), 2)

    def vehicle_type(self) -> VehicleType:
        return VehicleType.CAR


class Bike(Vehicle):
    def __init__(self, registration_no, mileage_km, engine_cc=150):
        super().__init__(registration_no, mileage_km)
        if engine_cc <= 0:
            raise ValueError("engine_cc must be positive")
        self.engine_cc = int(engine_cc)

    def daily_rate(self) -> float:
        return 800.0

    def late_fee(self, days_late: int) -> float:
        if days_late < 0:
            raise ValueError("days_late cannot be negative")
        return round(200.0 * max(0, days_late), 2)

    def vehicle_type(self) -> VehicleType:
        return VehicleType.BIKE


class Van(Vehicle):
    def __init__(self, registration_no, mileage_km, load_tonnes=1.5):
        super().__init__(registration_no, mileage_km)
        if load_tonnes <= 0:
            raise ValueError("load_tonnes must be positive")
        self.load_tonnes = float(load_tonnes)

    def daily_rate(self) -> float:
        return 4000.0

    def late_fee(self, days_late: int) -> float:
        if days_late < 0:
            raise ValueError("days_late cannot be negative")
        # vans: flat penalty for first 2 days, then steeper
        if days_late <= 0:
            return 0.0
        return round(1200.0 * min(days_late, 2)
                     + 2000.0 * max(0, days_late - 2), 2)

    def vehicle_type(self) -> VehicleType:
        return VehicleType.VAN


@dataclass
class Customer:
    customer_id: str
    name: str
    phone: str = ""

    def __post_init__(self) -> None:
        if not self.customer_id or not self.customer_id.strip():
            raise ValueError("customer_id must be non-empty")
        if not self.name or not self.name.strip():
            raise ValueError("customer name must be non-empty")


class Rental:
    """Rental COMPOSES a Vehicle and a Customer (HAS-A, not IS-A)."""

    def __init__(self, rental_id: str, vehicle: Vehicle,
                 customer: Customer, days: int, days_late: int = 0) -> None:
        if not rental_id or not rental_id.strip():
            raise ValueError("rental_id must be non-empty")
        if not isinstance(vehicle, Vehicle):
            raise TypeError("vehicle must be a Vehicle")
        if not isinstance(customer, Customer):
            raise TypeError("customer must be a Customer")
        if days <= 0:
            raise ValueError("days must be positive")
        if days_late < 0:
            raise ValueError("days_late cannot be negative")
        self.rental_id = rental_id.strip()
        self.vehicle = vehicle
        self.customer = customer
        self.days = int(days)
        self.days_late = int(days_late)

    def rental_amount(self) -> float:
        return round(self.vehicle.daily_rate() * self.days
                     + self.vehicle.late_fee(self.days_late), 2)

    def summary(self) -> str:
        return (f"{self.rental_id} | {self.vehicle.vehicle_type().value:4} "
                f"{self.vehicle.registration_no:10} | "
                f"{self.customer.name:12} | {self.days}d +{self.days_late}late "
                f"| amount={self.rental_amount():9.2f}")


# --- Task 5: god-class refactor ---
# BEFORE (anti-pattern): one class doing rental + billing + printing.
# Kept here as documentation of what NOT to do.
class GodRentalManager:  # noqa: illustrative only, not used below
    """Anti-pattern: manages booking AND pricing AND receipt printing."""

    def book_and_bill_and_print(self, *args, **kwargs):  # pragma: no cover
        raise NotImplementedError("god class: booking, billing and "
                                  "printing tangled in one place")


class BookingService:
    """Single responsibility: create rentals."""

    def __init__(self) -> None:
        self._rentals: list[Rental] = []

    def book(self, rental: Rental) -> Rental:
        self._rentals.append(rental)
        return rental

    def all_rentals(self) -> list[Rental]:
        return list(self._rentals)


class BillingService:
    """Single responsibility: money math only."""

    @staticmethod
    def total_revenue(rentals: list[Rental]) -> float:
        return round(sum(r.rental_amount() for r in rentals), 2)


class ReceiptPrinter:
    """Single responsibility: presentation only."""

    @staticmethod
    def print_receipt(rental: Rental) -> str:
        line = rental.summary()
        print("  RECEIPT: " + line)
        return line


def main() -> None:
    customers = [
        Customer("C001", "Ravi Teja", "98100-11223"),
        Customer("C002", "Sneha Pillai", "98200-44556"),
        Customer("C003", "Arun Kumar", "98300-77889"),
        Customer("C004", "Divya Rao", "98400-00112"),
    ]
    vehicles: list[Vehicle] = [
        Car("KA05MN1234", 45000),
        Bike("KA03JK5678", 22000),
        Van("KA01AB9999", 80000),
        Car("KA04PQ4321", 60000),
    ]
    rentals = [
        Rental("R001", vehicles[0], customers[0], days=3, days_late=0),
        Rental("R002", vehicles[1], customers[1], days=5, days_late=2),
        Rental("R003", vehicles[2], customers[2], days=2, days_late=3),
        Rental("R004", vehicles[3], customers[3], days=7, days_late=1),
    ]

    # Task 4: one polymorphic loop over all vehicle types
    booking = BookingService()
    for rental in rentals:
        booking.book(rental)
    print("Current rentals (one loop, polymorphic daily_rate/late_fee):")
    for rental in booking.all_rentals():
        ReceiptPrinter.print_receipt(rental)
    total = BillingService.total_revenue(booking.all_rentals())
    print(f"Total revenue from {len(rentals)} rentals: {total:,.2f}")

    # Task 1/2 demo: enum + encapsulation validation
    print("\nVehicleType members:", [v.value for v in VehicleType])
    try:
        Car("", 1000)
    except ValueError as exc:
        print("Validation demo (empty reg-no rejected):", exc)
    try:
        vehicles[0].mileage_km = -5
    except ValueError as exc:
        print("Validation demo (negative mileage rejected):", exc)
    try:
        Rental("RX", vehicles[0], customers[0], days=0)
    except ValueError as exc:
        print("Validation demo (zero days rejected):", exc)

    # Task 5 explanation
    print("\nGod-class refactor: the old GodRentalManager did booking + "
          "billing + printing in one class (three reasons to change). It was "
          "split into BookingService (rentals), BillingService (money) and "
          "ReceiptPrinter (output) - the Single Responsibility Principle: "
          "each class now has exactly one reason to change.")
    print("\nComposition vs inheritance in this design: Rental does NOT "
          "inherit from Vehicle/Customer (a rental IS NOT a car or a "
          "person); it HOLDS a Vehicle and a Customer (HAS-A composition). "
          "Inheritance is used only for genuine IS-A kinds (Car IS-A "
          "Vehicle sharing daily_rate/late_fee). This keeps Rental flexible "
          "- any Vehicle subtype plugs in without changing Rental.")


if __name__ == "__main__":
    main()
