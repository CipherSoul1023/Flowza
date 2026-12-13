from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://flowza:flowza@localhost:5432/flowza_db"
    REDIS_URL: str = "redis://localhost:6379"

    JWT_SECRET: str = "change-this"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 10080  # 7 days

    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000"]

    RESEND_API_KEY: str = ""

    class Config:
        env_file = ".env"


settings = Settings()
