from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.room import RoomCreate, RoomResponse, MediaResponse
from app.services.room_service import RoomService
from app.services.media_service import MediaService
from app.utils.exceptions import (
    RoomNotFoundError,
    UserNotFoundError,
    UnauthorizedError,
    MediaLimitExceededError,
    InvalidMediaTypeError,
    FileTooLargeError,
)

router = APIRouter()


@router.post("", response_model=RoomResponse, status_code=status.HTTP_201_CREATED)
async def create_room(
    room_data: RoomCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new room listing (Host only)."""
    service = RoomService(db)
    try:
        room = await service.create_room(room_data)
        return room
    except UserNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except UnauthorizedError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.get("/search", response_model=list[RoomResponse])
async def search_rooms(
    city: str,
    check_in_date: date,
    check_out_date: date,
    limit: int = Query(default=50, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """Search for available rooms by city and dates."""
    if check_in_date >= check_out_date:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Check-in date must be before check-out date",
        )
    if check_in_date < date.today():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Check-in date cannot be in the past",
        )

    service = RoomService(db)
    rooms = await service.search_rooms(city, check_in_date, check_out_date, limit, offset)
    return rooms


@router.get("/{room_id}", response_model=RoomResponse)
async def get_room(
    room_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Get room details by ID."""
    service = RoomService(db)
    try:
        room = await service.get_room(room_id)
        return room
    except RoomNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))


@router.delete("/{room_id}", response_model=RoomResponse)
async def deactivate_room(
    room_id: int,
    host_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Deactivate a room listing (Host only)."""
    service = RoomService(db)
    try:
        room = await service.deactivate_room(room_id, host_id)
        return room
    except RoomNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except UnauthorizedError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))


@router.post("/{room_id}/media", response_model=MediaResponse, status_code=status.HTTP_201_CREATED)
async def upload_media(
    room_id: int,
    host_id: int,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Upload a photo or video for a room (Host only)."""
    service = MediaService(db)
    try:
        media = await service.upload_media(room_id, host_id, file)
        return media
    except RoomNotFoundError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except UnauthorizedError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except MediaLimitExceededError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except InvalidMediaTypeError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except FileTooLargeError as e:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail=str(e))


@router.delete("/{room_id}/media/{media_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_media(
    room_id: int,
    media_id: int,
    host_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Delete a media file (Host only)."""
    service = MediaService(db)
    try:
        await service.delete_media(media_id, host_id)
    except UnauthorizedError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
