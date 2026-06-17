from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app import crud
from app.api import dispatch
from app.crud import DeleteResult
from app.database import get_db
from app.models import BookingStatus
from app.rate_limit import POST_RATE_LIMIT, limiter
from app.schemas import BookingCreate, BookingList, BookingRead

router = APIRouter(prefix="/bookings", tags=["bookings"])


@router.post("", response_model=BookingRead, status_code=status.HTTP_201_CREATED)
@limiter.limit(POST_RATE_LIMIT)
async def create_booking(
    request: Request,
    data: BookingCreate,
    db: AsyncSession = Depends(get_db),
) -> BookingRead:
    booking = await crud.create_booking(db, data)
    dispatch.enqueue_processing(booking.id)
    return BookingRead.model_validate(booking)


@router.get("/{booking_id}", response_model=BookingRead)
async def get_booking(
    booking_id: str,
    db: AsyncSession = Depends(get_db),
) -> BookingRead:
    booking = await crud.get_booking(db, booking_id)
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found")
    return BookingRead.model_validate(booking)


@router.get("", response_model=BookingList)
async def list_bookings(
    status: BookingStatus | None = None,
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
) -> BookingList:
    items, total = await crud.list_bookings(db, status, limit, offset)
    return BookingList(
        items=[BookingRead.model_validate(b) for b in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.delete("/{booking_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_booking(
    booking_id: str,
    db: AsyncSession = Depends(get_db),
) -> Response:
    result = await crud.delete_booking(db, booking_id)
    if result is DeleteResult.not_found:
        raise HTTPException(status_code=404, detail="Booking not found")
    if result is DeleteResult.not_pending:
        raise HTTPException(
            status_code=409, detail="Only pending bookings can be cancelled"
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
