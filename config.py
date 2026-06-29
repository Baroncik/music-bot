import json
from pydantic import field_validator
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    BOT_TOKEN: str
    ADMIN_IDS: list[int]
    GENIUS_API_KEY: str = ""
    DB_PATH: str = "data/music_bot.db"
    DOWNLOADS_DIR: str = "data/downloads"
    CACHE_DIR: str = "data/cache"
    MAX_SONG_SIZE_MB: int = 50
    DAILY_DOWNLOAD_LIMIT: int = 20
    PREMIUM_DAILY_LIMIT: int = 200
    THROTTLE_RATE: float = 0.5        # seconds
    FILE_CACHE_HOURS: int = 48
    LOG_LEVEL: str = "INFO"

    @field_validator("ADMIN_IDS", mode="before")
    @classmethod
    def parse_admin_ids(cls, v):
        if isinstance(v, str):
            v = v.strip()
            if not v:
                return []
            if v.startswith("[") and v.endswith("]"):
                try:
                    return json.loads(v)
                except Exception:
                    pass
            # Try splitting by comma or space
            return [int(x.strip()) for x in v.replace(",", " ").split() if x.strip().isdigit()]
        return v

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
