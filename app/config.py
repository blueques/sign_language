"""
Application configuration — loads from .env and provides
typed settings to every module via a singleton.
"""

import os
from typing import List
from pathlib import Path
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # ── General ──────────────────────────────────────────────
    APP_NAME: str = "AI Sign Language Communication System"
    DEBUG: bool = True
    VERSION: str = "1.0.0"

    # ── Database ─────────────────────────────────────────────
    DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'sign_language.db'}"

    # ── Security ─────────────────────────────────────────────
    SECRET_KEY: str = "change-me-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # ── File Storage ─────────────────────────────────────────
    UPLOAD_DIR: str = str(BASE_DIR / "uploads")
    MODELS_DIR: str = str(BASE_DIR / "models_trained")
    STATIC_DIR: str = str(BASE_DIR / "static")
    DATA_DIR: str = str(BASE_DIR / "data")
    MAX_FILE_SIZE_MB: int = 50

    # ── ML Models ────────────────────────────────────────────
    VOSK_MODEL_PATH: str = str(BASE_DIR / "models_trained" / "vosk-model-small-en-us-0.15")
    SIGN_MODEL_IMG_SIZE: int = 224
    SIGN_MODEL_SEQUENCE_LENGTH: int = 30
    SIGN_MODEL_NUM_FEATURES: int = 1662  # MediaPipe landmark features

    # ── Supported Languages ──────────────────────────────────
    SUPPORTED_LANGUAGES: List[str] = ["ASL", "KSL"]
    DEFAULT_LANGUAGE: str = "ASL"

    # ── CORS ─────────────────────────────────────────────────
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8080"]

    # ── WebSocket ────────────────────────────────────────────
    WS_HEARTBEAT_INTERVAL: int = 30
    WS_MAX_CONNECTIONS_PER_ROOM: int = 50

    @property
    def max_file_size_bytes(self) -> int:
        return self.MAX_FILE_SIZE_MB * 1024 * 1024

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()

# ── Ensure directories exist ─────────────────────────────────
for directory in [
    settings.UPLOAD_DIR,
    os.path.join(settings.UPLOAD_DIR, "audio"),
    os.path.join(settings.UPLOAD_DIR, "video"),
    settings.MODELS_DIR,
    settings.STATIC_DIR,
    os.path.join(settings.STATIC_DIR, "animations"),
    settings.DATA_DIR,
]:
    os.makedirs(directory, exist_ok=True)
