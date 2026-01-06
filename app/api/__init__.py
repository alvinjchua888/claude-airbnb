from fastapi import APIRouter

from app.api.users import router as users_router
from app.api.rooms import router as rooms_router
from app.api.bookings import router as bookings_router

api_router = APIRouter()
api_router.include_router(users_router, prefix="/users", tags=["users"])
api_router.include_router(rooms_router, prefix="/rooms", tags=["rooms"])
api_router.include_router(bookings_router, prefix="/bookings", tags=["bookings"])
