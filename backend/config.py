"""Application configuration loaded from environment variables."""
from __future__ import annotations

import os
import secrets
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _parse_origins(raw: str | None) -> list[str]:
    if not raw:
        return [
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:3000",
        ]
    return [o.strip() for o in raw.split(",") if o.strip()]


class Settings:
    PROJECT_NAME: str = "Twiggy Genie"
    VERSION: str = "1.0.0"

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'twiggy_genie.db').as_posix()}",
    )

    # Normalise Render/Heroku postgres:// URLs for SQLAlchemy 2.x
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

    _env_jwt_secret: str = os.getenv("JWT_SECRET", "")
    JWT_SECRET: str = _env_jwt_secret or secrets.token_hex(32)
    JWT_SECRET_IS_EPHEMERAL: bool = not bool(_env_jwt_secret)
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "10080"))

    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip()

    CORS_ORIGINS: list[str] = _parse_origins(os.getenv("CORS_ORIGINS"))
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:5173")
    BACKEND_URL: str = os.getenv("BACKEND_URL", "http://localhost:8000")

    ORDER_SIMULATOR_ENABLED: bool = _parse_bool(
        os.getenv("ORDER_SIMULATOR_ENABLED"), default=True
    )
    ORDER_STAGE_INTERVAL_SECONDS: int = max(
        3, int(os.getenv("ORDER_STAGE_INTERVAL_SECONDS", "15"))
    )

    CONFIRMATION_TTL_SECONDS: int = max(
        60, int(os.getenv("CONFIRMATION_TTL_SECONDS", "600"))
    )

    # Business rules
    TAX_RATE: float = 0.05  # 5% GST on food orders
    BASE_DELIVERY_FEE: float = 29.0
    PER_KM_DELIVERY_FEE: float = 5.0
    FREE_DELIVERY_THRESHOLD: float = 799.0
    HIGH_VALUE_THRESHOLD: float = 2000.0

    ENABLE_WEATHER_API: bool = _parse_bool(
        os.getenv("ENABLE_WEATHER_API"), default=True
    )

    RATE_LIMIT_PER_MINUTE: int = int(os.getenv("RATE_LIMIT_PER_MINUTE", "120"))

    DATASET_DIR: Path = Path(
        os.getenv("DATASET_DIR", str(BASE_DIR / "dataset" / "twiggy_genie_v1"))
    )

    SUPPORTED_CITIES: tuple[str, ...] = (
        "Bengaluru",
        "Mumbai",
        "Delhi",
        "Hyderabad",
        "Pune",
        "Chennai",
    )

    CITY_COORDS: dict[str, tuple[float, float]] = {
        "Bengaluru": (12.9716, 77.5946),
        "Mumbai": (19.0760, 72.8777),
        "Delhi": (28.6139, 77.2090),
        "Hyderabad": (17.3850, 78.4867),
        "Pune": (18.5204, 73.8567),
        "Chennai": (13.0827, 80.2707),
    }


settings = Settings()
