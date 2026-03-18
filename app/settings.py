from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    gemini_api_key: str | None = None

    jwt_secret: str = "dev-only-change-me"
    jwt_issuer: str = "trade-opportunities-api"
    jwt_audience: str = "trade-opportunities-clients"

    rate_limit_requests: int = 10
    rate_limit_window_seconds: int = 60

    search_results: int = 6
    http_timeout_seconds: float = 20.0


settings = Settings()

