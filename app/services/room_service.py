from datetime import date
from sqlalchemy import select, and_, not_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Room, Booking, BookingStatus, User, UserType
from app.schemas.room import RoomCreate
from app.utils.exceptions import RoomNotFoundError, UserNotFoundError, UnauthorizedError


class RoomService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_room(self, room_data: RoomCreate) -> Room:
        """Create a new room listing."""
        user = await self.db.get(User, room_data.host_id)
        if not user:
            raise UserNotFoundError(f"User {room_data.host_id} not found")
        if user.user_type != UserType.HOST:
            raise UnauthorizedError("Only hosts can create room listings")

        room = Room(
            host_id=room_data.host_id,
            city=room_data.city,
            price=room_data.price,
        )
        self.db.add(room)
        await self.db.commit()
        await self.db.refresh(room)
        return await self.get_room(room.id)

    async def get_room(self, room_id: int) -> Room:
        """Get a room by ID with media."""
        stmt = (
            select(Room)
            .options(selectinload(Room.media))
            .where(Room.id == room_id)
        )
        result = await self.db.execute(stmt)
        room = result.scalar_one_or_none()
        if not room:
            raise RoomNotFoundError(f"Room {room_id} not found")
        return room

    async def search_rooms(
        self,
        city: str,
        check_in_date: date,
        check_out_date: date,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Room]:
        """Search for available rooms by city and dates."""
        booked_rooms_subquery = (
            select(Booking.room_id)
            .where(
                and_(
                    Booking.status == BookingStatus.CONFIRMED,
                    Booking.check_in_date < check_out_date,
                    Booking.check_out_date > check_in_date,
                )
            )
            .scalar_subquery()
        )

        stmt = (
            select(Room)
            .options(selectinload(Room.media))
            .where(
                and_(
                    Room.city == city,
                    Room.is_active == True,
                    not_(Room.id.in_(booked_rooms_subquery)),
                )
            )
            .order_by(Room.price)
            .limit(limit)
            .offset(offset)
        )

        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def deactivate_room(self, room_id: int, host_id: int) -> Room:
        """Deactivate a room listing."""
        room = await self.get_room(room_id)
        if room.host_id != host_id:
            raise UnauthorizedError("Only the host can deactivate this room")
        room.is_active = False
        await self.db.commit()
        return await self.get_room(room_id)
