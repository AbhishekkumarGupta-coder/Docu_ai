"""Pydantic Settings for DocuAI configuration."""
from pydantic_settings import BaseSettings
from typing import List
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # App
    APP_NAME: str = "DocuAI"
    DEBUG: bool = False
    SECRET_KEY: str = "CHANGE_ME"
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000"]

    # Database
    MONGODB_URL: str = "mongodb://mongo:27017"
    MONGODB_DB_NAME: str = "docuai"

    # Redis
    REDIS_URL: str = "redis://redis:6379"
    CACHE_TTL: int = 3600

    # Gemini (used as OpenAI-compatible)
    GEMINI_API_KEY: str = ""
    GEMINI_CHAT_MODEL: str = "gemini-2.5-flash"
    GEMINI_EMBED_MODEL: str = "gemini-embedding-001"
    GEMINI_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta/openai/"

    # Auth
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # Rate limiting
    RATE_LIMIT_REQUESTS: int = 100
    RATE_LIMIT_WINDOW: int = 3600

    # Files
    MAX_FILE_SIZE_MB: int = 100
    ALLOWED_EXTENSIONS: List[str] = ["pdf", "mp3", "mp4", "wav", "m4a", "webm", "ogg"]

    # FAISS
    FAISS_INDEX_PATH: str = "/app/data/faiss_index"
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    TOP_K_RESULTS: int = 5

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()