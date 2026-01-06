from datetime import date
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Booking, BookingStatus, Room, User, UserType
from app.schemas.booking import BookingCreate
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


class BookingService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_booking(self, booking_data: BookingCreate) -> Booking:
        """
        Create a new booking with atomic consistency checks.
        Ensures no double-booking of rooms and no overlapping bookings for guests.
        """
        user = await self.db.get(User, booking_data.guest_id)
        if not user:
            raise UserNotFoundError(f"User {booking_data.guest_id} not found")
        if user.user_type != UserType.GUEST:
            raise UnauthorizedError("Only guests can make bookings")

        room = await self.db.get(Room, booking_data.room_id)
        if not room:
            raise RoomNotFoundError(f"Room {booking_data.room_id} not found")
        if not room.is_active:
            raise RoomNotAvailableError("Room is not available for booking")

        room_available = await self._check_room_availability(
            booking_data.room_id,
            booking_data.check_in_date,
            booking_data.check_out_date,
        )
        if not room_available:
            raise RoomNotAvailableError(
                f"Room {booking_data.room_id} is not available for the selected dates"
            )

        guest_available = await self._check_guest_availability(
            booking_data.guest_id,
            booking_data.check_in_date,
            booking_data.check_out_date,
        )
        if not guest_available:
            raise GuestOverlapError(
                "You already have a booking that overlaps with these dates"
            )

        booking = Booking(
            room_id=booking_data.room_id,
            guest_id=booking_data.guest_id,
            check_in_date=booking_data.check_in_date,
            check_out_date=booking_data.check_out_date,
            status=BookingStatus.CONFIRMED,
        )
        self.db.add(booking)
        await self.db.commit()
        await self.db.refresh(booking)
        return booking

    async def _check_room_availability(
        self,
        room_id: int,
        check_in_date: date,
        check_out_date: date,
    ) -> bool:
        """Check if a room is available for the given dates."""
        stmt = select(Booking).where(
            and_(
                Booking.room_id == room_id,
                Booking.status == BookingStatus.CONFIRMED,
                Booking.check_in_date < check_out_date,
                Booking.check_out_date > check_in_date,
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none() is None

    async def _check_guest_availability(
        self,
        guest_id: int,
        check_in_date: date,
        check_out_date: date,
    ) -> bool:
        """Check if a guest has any overlapping bookings."""
        stmt = select(Booking).where(
            and_(
                Booking.guest_id == guest_id,
                Booking.status == BookingStatus.CONFIRMED,
                Booking.check_in_date < check_out_date,
                Booking.check_out_date > check_in_date,
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none() is None

    async def get_booking(self, booking_id: int) -> Booking:
        """Get a booking by ID."""
        booking = await self.db.get(Booking, booking_id)
        if not booking:
            raise BookingNotFoundError(f"Booking {booking_id} not found")
        return booking

    async def cancel_booking(self, booking_id: int, user_id: int) -> Booking:
        """
        Cancel a booking.
        Both hosts and guests can cancel before the reservation begins.
        """
        stmt = (
            select(Booking)
            .options(selectinload(Booking.room))
            .where(Booking.id == booking_id)
        )
        result = await self.db.execute(stmt)
        booking = result.scalar_one_or_none()

        if not booking:
            raise BookingNotFoundError(f"Booking {booking_id} not found")

        if booking.status == BookingStatus.CANCELLED:
            raise BookingAlreadyCancelledError("Booking is already cancelled")

        is_guest = booking.guest_id == user_id
        is_host = booking.room.host_id == user_id
        if not is_guest and not is_host:
            raise UnauthorizedError("Only the guest or host can cancel this booking")

        if booking.check_in_date <= date.today():
            raise BookingCannotBeCancelledError(
                "Cannot cancel a booking that has already started"
            )

        booking.status = BookingStatus.CANCELLED
        await self.db.commit()
        await self.db.refresh(booking)
        return booking

    async def get_host_bookings(
        self,
        host_id: int,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Booking]:
        """Get all bookings for rooms owned by a host."""
        stmt = (
            select(Booking)
            .join(Room)
            .where(Room.host_id == host_id)
            .order_by(Booking.check_in_date.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_guest_bookings(
        self,
        guest_id: int,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Booking]:
        """Get all bookings made by a guest."""
        stmt = (
            select(Booking)
            .where(Booking.guest_id == guest_id)
            .order_by(Booking.check_in_date.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.db.execute(stmt)
        return list(result.scalars().all())
