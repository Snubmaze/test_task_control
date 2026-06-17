import enum

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Booking, BookingStatus
from app.schemas import BookingCreate


class DeleteResult(str, enum.Enum):
    deleted = "deleted"
    not_found = "not_found"
    not_pending = "not_pending"


async def create_booking(db: AsyncSession, data: BookingCreate) -> Booking:
    booking = Booking(
        name=data.name,
        datetime=data.datetime,
        service_type=data.service_type.value,
        status=BookingStatus.pending.value,
    )
    db.add(booking)
    await db.commit()
    await db.refresh(booking)
    return booking


async def get_booking(db: AsyncSession, booking_id: str) -> Booking | None:
    return await db.get(Booking, booking_id)


async def list_bookings(
    db: AsyncSession,
    status: BookingStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[Booking], int]:
    query = select(Booking)
    count_query = select(func.count()).select_from(Booking)
    if status is not None:
        query = query.where(Booking.status == status.value)
        count_query = count_query.where(Booking.status == status.value)

    query = query.order_by(Booking.created_at.desc()).limit(limit).offset(offset)

    items = list((await db.scalars(query)).all())
    total = (await db.scalar(count_query)) or 0
    return items, total


async def delete_booking(db: AsyncSession, booking_id: str) -> DeleteResult:
    booking = await db.get(Booking, booking_id)
    if booking is None:
        return DeleteResult.not_found
    if booking.status != BookingStatus.pending.value:
        return DeleteResult.not_pending
    await db.delete(booking)
    await db.commit()
    return DeleteResult.deleted
