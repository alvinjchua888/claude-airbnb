from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.booking import BookingCreate, BookingResponse
from app.services.booking_service import BookingService
from app.utils.exceptions import (
    RoomNotFoundError,
    RoomNotAvailableError,
    GuestOverlapError,
    BookingNotFoundError,
    BookingAlreadyCancelledError,
    BookingCannotBeCancelledError,
    UserNotFoundError,
    UnauthorizedError,
)

router = APIRouter()


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
async def create_booking(
    booking_data: BookingCreate,
    db: AsyncSession = Depends(get_db),
):
    """Book a room (Guest only). Instant booking - no host approval required."""
    service = BookingService(db)
    try:
        booking = await service.create_booking(booking_data)
        return booking
    except UserNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except UnauthorizedError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except RoomNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except RoomNotAvailableError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
    except GuestOverlapError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.get("/{booking_id}", response_model=BookingResponse)
async def get_booking(
    booking_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get booking details by ID."""
    service = BookingService(db)
    try:
        booking = await service.get_booking(booking_id)
        return booking
    except BookingNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.delete("/{booking_id}", response_model=BookingResponse)
async def cancel_booking(
    booking_id: int,
    user_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Cancel a booking (Host or Guest). Can only cancel before check-in date."""
    service = BookingService(db)
    try:
        booking = await service.cancel_booking(booking_id, user_id)
        return booking
    except BookingNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except BookingAlreadyCancelledError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except BookingCannotBeCancelledError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except UnauthorizedError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.get("/hosts/{host_id}", response_model=list[BookingResponse])
async def get_host_bookings(
    host_id: int,
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """View all bookings for a host's rooms."""
    service = BookingService(db)
    bookings = await service.get_host_bookings(host_id, limit, offset)
    return bookings


@router.get("/guests/{guest_id}", response_model=list[BookingResponse])
async def get_guest_bookings(
    guest_id: int,
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """View all bookings made by a guest."""
    service = BookingService(db)
    bookings = await service.get_guest_bookings(guest_id, limit, offset)
    return bookings
