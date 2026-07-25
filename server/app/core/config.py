from functools import lru_cache
from typing import Any

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Myntra Moments API"
    app_env: str = "development"
    debug: bool = False
    api_prefix: str = "/api"
    frontend_url: str = "http://localhost:5173"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    backend_port: int = 8000
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "myntra_moments"
    jwt_secret: str = Field(default="change-this-development-secret", min_length=16)
    jwt_algorithm: str = "HS256"
    jwt_expires_in_minutes: int = 60 * 24 * 3
    cookie_name: str = "myntra_moments_token"
    cookie_domain: str | None = None
    cookie_secure: bool | None = None
    cookie_samesite: str | None = None
    cloudinary_cloud_name: str = ""
    cloudinary_api_key: str = ""
    cloudinary_api_secret: str = ""
    ai_provider: str = "heuristic"
    ai_api_key: str = ""
    ai_model: str = "myntra-moments-heuristic"
    ai_enabled: bool = False
    ai_timeout_seconds: float = 3.5
    ai_retry_attempts: int = 2

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", case_sensitive=False, extra="ignore"
    )

    @field_validator("debug", "cookie_secure", "ai_enabled", mode="before")
    @classmethod
    def normalize_boolean(cls, value: Any):
        if isinstance(value, bool) or value is None:
            return value
        if isinstance(value, str):
            lowered = value.strip().lower()
            if lowered in {"1", "true", "yes", "on"}:
                return True
            if lowered in {"0", "false", "no", "off", "release", "production", ""}:
                return False
        return value

    @field_validator("cors_origins", mode="before")
    @classmethod
    def normalize_cors_origins(cls, value: Any):
        if isinstance(value, str):
            parsed = [item.strip() for item in value.split(",") if item.strip()]
            return parsed or ["http://localhost:5173"]
        return value

    @field_validator("cookie_domain", "cookie_samesite", mode="before")
    @classmethod
    def normalize_optional_cookie_values(cls, value: Any):
        if value is None:
            return None
        if isinstance(value, str):
            lowered = value.strip().lower()
            return lowered or None
        return value

    @property
    def is_production(self) -> bool:
        return self.app_env.strip().lower() == "production"

    @property
    def resolved_cookie_secure(self) -> bool:
        if self.cookie_secure is not None:
            return self.cookie_secure
        return self.is_production

    @property
    def resolved_cookie_samesite(self) -> str:
        if self.cookie_samesite:
            return self.cookie_samesite
        return "none" if self.resolved_cookie_secure else "lax"

    @model_validator(mode="after")
    def validate_cookie_configuration(self):
        if self.resolved_cookie_samesite == "none" and not self.resolved_cookie_secure:
            raise ValueError("SameSite=None cookies require COOKIE_SECURE=true.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
