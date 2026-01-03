from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    log_level: str = "INFO"

    anthropic_api_key: str
    anthropic_heavy_model: str = "claude-opus-4-5-20251101"
    anthropic_medium_model: str = "claude-haiku-4-5-20251001"
    anthropic_light_model: str = "claude-sonnet-4-5-20250929"

    elevenlabs_api_key: str
    elevenlabs_model: str = "eleven_v3"

    hf_token: str | None = None

    library_path: str = "./library"
    output_path: str = "./output"


settings = Settings()
