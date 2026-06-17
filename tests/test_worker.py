import uuid
from datetime import datetime, timezone

import pytest
from structlog.testing import capture_logs

from app.models import Booking, BookingStatus, ServiceType
from app.worker import tasks
from app.worker.external import ExternalServiceError


def make_booking(session_factory) -> str:
    booking_id = str(uuid.uuid4())
    with session_factory() as s:
        s.add(
            Booking(
                id=booking_id,
                name="Pavel",
                datetime=datetime.now(timezone.utc),
                service_type=ServiceType.meeting.value,
                status=BookingStatus.pending.value,
            )
        )
        s.commit()
    return booking_id


def status_of(session_factory, booking_id: str) -> str:
    with session_factory() as s:
        return s.get(Booking, booking_id).status


def test_success_confirms_and_notifies(worker_db, monkeypatch):
    booking_id = make_booking(worker_db)
    monkeypatch.setattr(tasks, "call_external_service", lambda bid: True)

    with capture_logs() as cap:
        result = tasks.process_booking.apply(args=[booking_id]).get()

    assert result == BookingStatus.confirmed.value
    assert status_of(worker_db, booking_id) == BookingStatus.confirmed.value
    assert any(e["event"] == "notification_sent" for e in cap)


def test_failure_sets_failed_when_retries_exhausted(worker_db, monkeypatch):
    booking_id = make_booking(worker_db)

    def always_fails(bid):
        raise ExternalServiceError("boom")

    monkeypatch.setattr(tasks, "call_external_service", always_fails)
    monkeypatch.setattr(tasks.process_booking, "max_retries", 0)

    result = tasks.process_booking.apply(args=[booking_id]).get()

    assert result == BookingStatus.failed.value
    assert status_of(worker_db, booking_id) == BookingStatus.failed.value


def test_transient_failure_triggers_retry(worker_db, monkeypatch):
    from celery.exceptions import Retry

    booking_id = make_booking(worker_db)

    def always_fails(bid):
        raise ExternalServiceError("boom")

    monkeypatch.setattr(tasks, "call_external_service", always_fails)

    with pytest.raises(Retry):
        tasks.process_booking.apply(args=[booking_id], throw=True).get()
    assert status_of(worker_db, booking_id) == BookingStatus.pending.value


def test_idempotent_repeat_does_not_duplicate(worker_db, monkeypatch):
    booking_id = make_booking(worker_db)
    monkeypatch.setattr(tasks, "call_external_service", lambda bid: True)

    with capture_logs() as cap:
        tasks.process_booking.apply(args=[booking_id]).get()
        first = status_of(worker_db, booking_id)
        tasks.process_booking.apply(args=[booking_id]).get()
        second = status_of(worker_db, booking_id)

    events = [e["event"] for e in cap]
    assert first == second == BookingStatus.confirmed.value
    assert events.count("notification_sent") == 1
    assert "already_processed" in events


def test_missing_booking_is_noop(worker_db, monkeypatch):
    monkeypatch.setattr(tasks, "call_external_service", lambda bid: True)
    result = tasks.process_booking.apply(args=[str(uuid.uuid4())]).get()
    assert result == "not_found"
