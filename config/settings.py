"""
MediAgent-X — Centralized Configuration
Loads all settings from environment variables via .env file.
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional
from functools import lru_cache
import os


class Settings(BaseSettings):
    """Application settings loaded from .env file."""

    # ── App ──
    app_env: str = Field(default="development", alias="APP_ENV")
    app_port: int = Field(default=8000, alias="APP_PORT")
    app_host: str = Field(default="0.0.0.0", alias="APP_HOST")
    app_version: str = "0.1.0"
    app_title: str = "MediAgent-X"

    # ── LLM ──
    llm_provider: str = Field(default="openai", alias="LLM_PROVIDER")
    llm_model: str = Field(default="gpt-4o", alias="LLM_MODEL")
    openai_api_key: Optional[str] = Field(default=None, alias="OPENAI_API_KEY")
    anthropic_api_key: Optional[str] = Field(default=None, alias="ANTHROPIC_API_KEY")

    # ── Firebase ──
    firebase_credentials_path: Optional[str] = Field(
        default=None, alias="FIREBASE_CREDENTIALS_PATH"
    )
    firebase_project_id: str = Field(
        default="mediagent-x", alias="FIREBASE_PROJECT_ID"
    )
    firebase_api_key: Optional[str] = Field(
        default=None, alias="FIREBASE_API_KEY"
    )

    # ── SMTP (Email) ──
    smtp_host: str = Field(default="smtp.gmail.com", alias="SMTP_HOST")
    smtp_port: int = Field(default=587, alias="SMTP_PORT")
    smtp_user: Optional[str] = Field(default=None, alias="SMTP_USER")
    smtp_password: Optional[str] = Field(default=None, alias="SMTP_PASSWORD")
    smtp_from_name: str = Field(default="MediAgent-X", alias="SMTP_FROM_NAME")

    # ── External APIs ──
    openfda_api_key: Optional[str] = Field(default=None, alias="OPENFDA_API_KEY")

    # ── File Uploads ──
    upload_dir: str = Field(default="uploads", alias="UPLOAD_DIR")

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def upload_path(self) -> str:
        """Absolute path to uploads directory."""
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(base, self.upload_dir)
        os.makedirs(path, exist_ok=True)
        return path

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        populate_by_name = True
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()
