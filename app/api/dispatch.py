from app.worker.tasks import process_booking


def enqueue_processing(booking_id: str) -> None:
    process_booking.delay(booking_id)
