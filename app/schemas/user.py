from datetime import datetime
from pydantic import BaseModel, EmailStr, ConfigDict

from app.models.user import UserType


class UserCreate(BaseModel):
    email: EmailStr
    name: str
    user_type: UserType


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str
    user_type: UserType
    created_at: datetime
