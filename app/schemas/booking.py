from datetime import datetime, date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, model_validator

from app.models.booking import BookingStatus


class BookingCreate(BaseModel):
    guest_id: int
    room_id: int
    check_in_date: date
    check_out_date: date

    @model_validator(mode="after")
    def validate_dates(self) -> "BookingCreate":
        if self.check_in_date >= self.check_out_date:
            raise ValueError("Check-in date must be before check-out date")
        if self.check_in_date < date.today():
            raise ValueError("Check-in date cannot be in the past")
        return self


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    room_id: int
    guest_id: int
    check_in_date: date
    check_out_date: date
    status: BookingStatus
    created_at: datetime


class BookingWithRoomResponse(BookingResponse):
    room_city: str
    room_price: Decimal
