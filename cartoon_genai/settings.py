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
    anthropic_model: str = "claude-opus-4-5-20251101"
    anthropic_validation_model: str = "claude-haiku-4-5-20251001"

    leonardo_api_key: str

    elevenlabs_api_key: str
    elevenlabs_model: str = "eleven_v3"

    library_path: str = "./library"
    output_path: str = "./output"


settings = Settings()
