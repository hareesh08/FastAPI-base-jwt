from pydantic_settings import BaseSettings, SettingsConfigDict
from urllib.parse import urlparse


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    DATABASE_URL: str = "sqlite+aiosqlite:///./app.db"
    SECRET_KEY: str = "change-me-to-a-random-64-char-string"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: list[str] = ["*"]

    @property
    def db_dialect(self) -> str:
        parsed = urlparse(self.DATABASE_URL.split("://", 1)[-1] if "://" in self.DATABASE_URL else self.DATABASE_URL)
        scheme = self.DATABASE_URL.split("+")[0] if "+" in self.DATABASE_URL else self.DATABASE_URL.split("://")[0]
        if "sqlite" in scheme:
            return "sqlite"
        elif "postgresql" in scheme or "asyncpg" in scheme:
            return "postgresql"
        elif "mysql" in scheme or "aiomysql" in scheme:
            return "mysql"
        return scheme


settings = Settings()
