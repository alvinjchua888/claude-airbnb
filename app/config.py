from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    app_name: str = "Marketplace Reservation System"
    database_url: str = "sqlite+aiosqlite:///./marketplace.db"
    media_dir: Path = Path("media")
    max_photos_per_room: int = 10
    max_video_size_mb: int = 25
    allowed_image_types: list[str] = ["image/jpeg", "image/png", "image/webp"]
    allowed_video_types: list[str] = ["video/mp4", "video/webm"]

    class Config:
        env_file = ".env"


settings = Settings()
