"""Travel booking service unit-tested with mocked dependencies (Day 18, Set 2).

BookingService depends on two collaborators that are mocked in tests:
  BookingDAO     - database access (seat inventory + persisting bookings).
  PaymentGateway - external card charging.

Business rules:
  B1 - At least one seat must be requested.
  B2 - Requested seats must not exceed the seats available for the trip.
  B3 - Booking must be made at least 24 hours before departure
       (time-dependent rule; uses module-level ``datetime`` so tests can
       patch ``booking_service.datetime``).
  B4 - On payment failure the booking must NOT be persisted.
"""

from datetime import datetime, timedelta

MIN_HOURS_BEFORE_DEPARTURE = 24


class BookingError(Exception):
    """Base error for booking failures."""


class SeatUnavailableError(BookingError):
    """Raised when the seat-availability rule (B1/B2) is violated."""


class TooLateError(BookingError):
    """Raised when booking inside the 24-hour window (B3)."""


class PaymentError(BookingError):
    """Raised by the payment gateway when charging fails."""


class DatabaseError(BookingError):
    """Raised by the DAO when persistence fails."""


class BookingDAO:
    """Real DAO would talk to the database; never used directly in tests."""

    def get_available_seats(self, trip_id):
        raise NotImplementedError("database access not available in unit tests")

    def save_booking(self, booking):
        raise NotImplementedError("database access not available in unit tests")


class PaymentGateway:
    """Real gateway would call the payment provider; mocked in tests."""

    def charge(self, amount, card_token):
        raise NotImplementedError("payment provider not available in unit tests")


class BookingService:
    """Books trips, delegating persistence to BookingDAO and charging to
    PaymentGateway."""

    def __init__(self, dao, gateway):
        if dao is None or gateway is None:
            raise ValueError("dao and gateway are required")
        self.dao = dao
        self.gateway = gateway

    def seats_available(self, trip_id, seats):
        """Seat-availability rule (B1/B2): True when the request can be met."""
        if seats < 1:
            return False
        return seats <= self.dao.get_available_seats(trip_id)

    def book_trip(self, customer, trip_id, seats, amount, card_token,
                  departure):
        """Book ``seats`` seats; returns the persisted booking reference.

        Raises SeatUnavailableError, TooLateError, PaymentError or
        DatabaseError following rules B1-B4.
        """
        if not customer:
            raise ValueError("customer is required")
        if amount <= 0:
            raise ValueError("amount must be positive")
        if not self.seats_available(trip_id, seats):
            raise SeatUnavailableError(
                "cannot book %d seat(s) for trip %s" % (seats, trip_id)
            )
        now = datetime.now()
        if departure - now < timedelta(hours=MIN_HOURS_BEFORE_DEPARTURE):
            raise TooLateError("bookings close 24 hours before departure")
        receipt = self.gateway.charge(amount, card_token)  # B4: charge first
        booking = {
            "customer": customer,
            "trip_id": trip_id,
            "seats": seats,
            "amount": amount,
            "receipt": receipt,
            "booked_at": now.isoformat(),
        }
        return self.dao.save_booking(booking)
