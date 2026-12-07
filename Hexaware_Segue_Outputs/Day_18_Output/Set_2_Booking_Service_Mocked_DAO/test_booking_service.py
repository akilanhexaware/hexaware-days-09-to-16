"""Unit tests for BookingService with fully mocked DAO and payment gateway.

Uses Mock/MagicMock with return_value and side_effect, verifies
interactions with assert_called_once_with / assert_not_called, patches
booking_service.datetime for the 24-hour rule, and parametrises the
seat-availability rule.
"""
from datetime import datetime, timedelta
from unittest import mock

import pytest

import booking_service
from booking_service import (
    BookingService,
    DatabaseError,
    PaymentError,
    SeatUnavailableError,
    TooLateError,
)

TRIP = "TRIP-100"
CUSTOMER = "Asha Verma"
CARD = "card-token-1"
FARE = 4500.0


@pytest.fixture()
def dao():
    return mock.MagicMock(name="BookingDAO")


@pytest.fixture()
def gateway():
    return mock.MagicMock(name="PaymentGateway")


@pytest.fixture()
def service(dao, gateway):
    return BookingService(dao, gateway)


@pytest.fixture()
def departure():
    return datetime(2026, 3, 10, 10, 0, 0)


def _now():
    return datetime(2026, 3, 1, 10, 0, 0)


# ------------------------------------------------------------- success
def test_success_charges_then_saves(service, dao, gateway, departure):
    dao.get_available_seats.return_value = 10
    gateway.charge.return_value = "rcpt-1"
    dao.save_booking.return_value = "BK-1"
    with mock.patch.object(booking_service, "datetime") as mock_dt:
        mock_dt.now.return_value = _now()
        ref = service.book_trip(CUSTOMER, TRIP, 2, FARE, CARD, departure)
    assert ref == "BK-1"
    dao.get_available_seats.assert_called_once_with(TRIP)
    gateway.charge.assert_called_once_with(FARE, CARD)
    saved = dao.save_booking.call_args[0][0]
    assert saved["customer"] == CUSTOMER
    assert saved["seats"] == 2
    assert saved["receipt"] == "rcpt-1"
    dao.save_booking.assert_called_once()


# ------------------------------------------------------------- payment failure
def test_payment_failure_does_not_persist(service, dao, gateway, departure):
    dao.get_available_seats.return_value = 10
    gateway.charge.side_effect = PaymentError("card declined")
    with mock.patch.object(booking_service, "datetime") as mock_dt:
        mock_dt.now.return_value = _now()
        with pytest.raises(PaymentError, match="card declined"):
            service.book_trip(CUSTOMER, TRIP, 2, FARE, CARD, departure)
    dao.save_booking.assert_not_called()


# ------------------------------------------------------------- database failure
def test_database_failure_propagates_after_charge(
        service, dao, gateway, departure):
    dao.get_available_seats.return_value = 10
    gateway.charge.return_value = "rcpt-9"
    dao.save_booking.side_effect = DatabaseError("connection lost")
    with mock.patch.object(booking_service, "datetime") as mock_dt:
        mock_dt.now.return_value = _now()
        with pytest.raises(DatabaseError, match="connection lost"):
            service.book_trip(CUSTOMER, TRIP, 2, FARE, CARD, departure)
    gateway.charge.assert_called_once_with(FARE, CARD)


# ------------------------------------------------------------- seat rule
@pytest.mark.parametrize(
    "available,requested,expected",
    [
        (10, 1, True),    # minimum request
        (10, 10, True),   # boundary: exactly all seats
        (10, 11, False),  # boundary: one more than available
        (10, 0, False),   # edge: zero seats
        (10, -2, False),  # edge: negative seats
        (0, 1, False),    # edge: sold-out trip
    ],
)
def test_seat_availability_rule(service, dao, available, requested, expected):
    dao.get_available_seats.return_value = available
    assert service.seats_available(TRIP, requested) is expected


def test_no_seats_means_no_charge_and_no_save(service, dao, gateway,
                                              departure):
    dao.get_available_seats.return_value = 1
    with mock.patch.object(booking_service, "datetime") as mock_dt:
        mock_dt.now.return_value = _now()
        with pytest.raises(SeatUnavailableError):
            service.book_trip(CUSTOMER, TRIP, 5, FARE, CARD, departure)
    gateway.charge.assert_not_called()
    dao.save_booking.assert_not_called()


# ------------------------------------------------------------- time rule
def test_booking_inside_24h_window_rejected(service, dao, gateway):
    dao.get_available_seats.return_value = 10
    late_departure = _now() + timedelta(hours=23)
    with mock.patch.object(booking_service, "datetime") as mock_dt:
        mock_dt.now.return_value = _now()
        with pytest.raises(TooLateError, match="24 hours"):
            service.book_trip(CUSTOMER, TRIP, 2, FARE, CARD, late_departure)
    gateway.charge.assert_not_called()
    dao.save_booking.assert_not_called()


def test_booking_exactly_24h_before_allowed(service, dao, gateway):
    dao.get_available_seats.return_value = 10
    gateway.charge.return_value = "rcpt-2"
    dao.save_booking.return_value = "BK-2"
    edge_departure = _now() + timedelta(hours=24)
    with mock.patch.object(booking_service, "datetime") as mock_dt:
        mock_dt.now.return_value = _now()
        ref = service.book_trip(CUSTOMER, TRIP, 2, FARE, CARD, edge_departure)
    assert ref == "BK-2"


# ------------------------------------------------------------- validation
@pytest.mark.parametrize("customer", ["", None])
def test_missing_customer_raises(service, customer, departure):
    with pytest.raises(ValueError, match="customer is required"):
        service.book_trip(customer, TRIP, 1, FARE, CARD, departure)


@pytest.mark.parametrize("amount", [0, -100.0])
def test_non_positive_amount_raises(service, amount, departure):
    with pytest.raises(ValueError, match="amount must be positive"):
        service.book_trip(CUSTOMER, TRIP, 1, amount, CARD, departure)


def test_service_requires_collaborators():
    with pytest.raises(ValueError, match="dao and gateway are required"):
        BookingService(None, mock.MagicMock())


def test_real_collaborators_refuse_io():
    """The unmocked DAO/gateway must fail loudly, never silently succeed."""
    from booking_service import BookingDAO, PaymentGateway
    dao, gateway = BookingDAO(), PaymentGateway()
    with pytest.raises(NotImplementedError):
        dao.get_available_seats(TRIP)
    with pytest.raises(NotImplementedError):
        dao.save_booking({})
    with pytest.raises(NotImplementedError):
        gateway.charge(FARE, CARD)
