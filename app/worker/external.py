import random

from app.config import settings


class ExternalServiceError(Exception):
    pass


def call_external_service(booking_id: str) -> bool:
    if random.random() < settings.failure_rate:
        raise ExternalServiceError(f"external service failed for booking {booking_id}")
    return True
