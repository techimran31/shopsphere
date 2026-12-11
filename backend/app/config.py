"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Centralized configuration using Pydantic BaseSettings."""

    APP_NAME: str = "ShopSphere"
    APP_ENV: str = "development"
    DEBUG: bool = True

    SECRET_KEY: str = "dev-secret-key-change-in-production-shopsphere-2026"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    DATABASE_URL: str = "mysql+aiomysql://root:password@localhost:3306/shopsphere"
    SYNC_DATABASE_URL: str = "mysql+pymysql://root:password@localhost:3306/shopsphere"

    CORS_ORIGINS: str = "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5500,http://127.0.0.1:5500"

    PAYMENT_GATEWAY_PROVIDER: str = "razorpay_sandbox"
    PAYMENT_GATEWAY_KEY: str = "rzp_test_shopsphere_sandbox_key"
    PAYMENT_GATEWAY_SECRET: str = "rzp_test_shopsphere_sandbox_secret"

    FREE_SHIPPING_THRESHOLD: float = 999.00
    FLAT_SHIPPING_FEE: float = 49.00
    TAX_RATE: float = 0.00

    UPLOAD_DIR: str = str(BASE_DIR / "uploads")
    MAX_UPLOAD_SIZE_MB: int = 5

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]


@lru_cache()
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
