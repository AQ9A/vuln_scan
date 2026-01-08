from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    SECRET_KEY: str = "dev-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    DATABASE_URL: str = "postgresql://vulnscope:vulnscope_dev@localhost:5432/vulnscope"
    REDIS_URL: str = "redis://localhost:6379/0"
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "production")
    E2E_SEED: bool = os.getenv("E2E_SEED", "false").lower() == "true"

    class Config:
        env_file = ".env"


settings = Settings()

