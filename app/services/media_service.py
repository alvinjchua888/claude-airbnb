import os
import uuid
from pathlib import Path
from fastapi import UploadFile
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models import Media, MediaType, Room
from app.utils.exceptions import (
    RoomNotFoundError,
    MediaLimitExceededError,
    InvalidMediaTypeError,
    FileTooLargeError,
    UnauthorizedError,
)


class MediaService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def upload_media(
        self,
        room_id: int,
        host_id: int,
        file: UploadFile,
    ) -> Media:
        """Upload a photo or video for a room."""
        room = await self.db.get(Room, room_id)
        if not room:
            raise RoomNotFoundError(f"Room {room_id} not found")
        if room.host_id != host_id:
            raise UnauthorizedError("Only the host can upload media for this room")

        content_type = file.content_type or ""
        if content_type in settings.allowed_image_types:
            media_type = MediaType.PHOTO
        elif content_type in settings.allowed_video_types:
            media_type = MediaType.VIDEO
        else:
            raise InvalidMediaTypeError(
                f"Invalid media type: {content_type}. "
                f"Allowed: {settings.allowed_image_types + settings.allowed_video_types}"
            )

        await self._check_media_limits(room_id, media_type)

        content = await file.read()
        file_size = len(content)

        if media_type == MediaType.VIDEO:
            max_size = settings.max_video_size_mb * 1024 * 1024
            if file_size > max_size:
                raise FileTooLargeError(
                    f"Video exceeds maximum size of {settings.max_video_size_mb}MB"
                )

        room_media_dir = settings.media_dir / str(room_id)
        room_media_dir.mkdir(parents=True, exist_ok=True)

        file_extension = self._get_extension(file.filename or "", content_type)
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = room_media_dir / unique_filename

        with open(file_path, "wb") as f:
            f.write(content)

        media = Media(
            room_id=room_id,
            file_path=str(file_path),
            media_type=media_type,
            file_size=file_size,
        )
        self.db.add(media)
        await self.db.commit()
        await self.db.refresh(media)
        return media

    async def _check_media_limits(self, room_id: int, media_type: MediaType) -> None:
        """Check if media upload limits are exceeded."""
        if media_type == MediaType.PHOTO:
            stmt = select(func.count(Media.id)).where(
                Media.room_id == room_id,
                Media.media_type == MediaType.PHOTO,
            )
            result = await self.db.execute(stmt)
            count = result.scalar() or 0
            if count >= settings.max_photos_per_room:
                raise MediaLimitExceededError(
                    f"Maximum of {settings.max_photos_per_room} photos per room"
                )
        else:
            stmt = select(func.count(Media.id)).where(
                Media.room_id == room_id,
                Media.media_type == MediaType.VIDEO,
            )
            result = await self.db.execute(stmt)
            count = result.scalar() or 0
            if count >= 1:
                raise MediaLimitExceededError("Only one video per room is allowed")

    def _get_extension(self, filename: str, content_type: str) -> str:
        """Get file extension from filename or content type."""
        if filename and "." in filename:
            return Path(filename).suffix.lower()
        type_to_ext = {
            "image/jpeg": ".jpg",
            "image/png": ".png",
            "image/webp": ".webp",
            "video/mp4": ".mp4",
            "video/webm": ".webm",
        }
        return type_to_ext.get(content_type, "")

    async def delete_media(self, media_id: int, host_id: int) -> None:
        """Delete a media file."""
        media = await self.db.get(Media, media_id)
        if not media:
            return

        room = await self.db.get(Room, media.room_id)
        if room and room.host_id != host_id:
            raise UnauthorizedError("Only the host can delete media for this room")

        if os.path.exists(media.file_path):
            os.remove(media.file_path)

        await self.db.delete(media)
        await self.db.commit()
