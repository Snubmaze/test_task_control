from app.config import settings
from app.logging_config import get_logger
from app.models import Booking, BookingStatus
from app.worker.celery_app import celery_app
from app.worker.db import SyncSessionLocal
from app.worker.external import ExternalServiceError, call_external_service

logger = get_logger("worker")

BACKOFF_CAP_SECONDS = 60


@celery_app.task(bind=True, max_retries=settings.max_retries, name="process_booking")
def process_booking(self, booking_id: str) -> str:
    log = logger.bind(booking_id=booking_id, attempt=self.request.retries)

    with SyncSessionLocal() as db:
        booking = db.get(Booking, booking_id)

        if booking is None:
            log.info("booking_not_found")
            return "not_found"
        if booking.status != BookingStatus.pending.value:
            log.info("already_processed", status=booking.status)
            return booking.status

        try:
            call_external_service(booking_id)
        except ExternalServiceError as exc:
            log.warning("external_service_failed", error=str(exc))
            if self.request.retries >= self.max_retries:
                booking.status = BookingStatus.failed.value
                db.commit()
                log.error("booking_failed")
                return BookingStatus.failed.value
            countdown = min(2**self.request.retries, BACKOFF_CAP_SECONDS)
            raise self.retry(exc=exc, countdown=countdown)

        booking.status = BookingStatus.confirmed.value
        db.commit()
        log.info("notification_sent", channel="mock")
        return BookingStatus.confirmed.value
