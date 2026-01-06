from datetime import datetime, date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field

from app.models.media import MediaType


class RoomCreate(BaseModel):
    host_id: int
    city: str = Field(..., min_length=1, max_length=100)
    price: Decimal = Field(..., gt=0, decimal_places=2)


class MediaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    file_path: str
    media_type: MediaType
    file_size: int
    created_at: datetime


class RoomResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    host_id: int
    city: str
    price: Decimal
    is_active: bool
    created_at: datetime
    media: list[MediaResponse] = []


class RoomSearchParams(BaseModel):
    city: str
    check_in_date: date
    check_out_date: date

    def validate_dates(self) -> None:
        if self.check_in_date >= self.check_out_date:
            raise ValueError("Check-in date must be before check-out date")
        if self.check_in_date < date.today():
            raise ValueError("Check-in date cannot be in the past")
