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

    recraft_api_key: str
    recraft_base_url: str = "https://external.api.recraft.ai/v1"

    elevenlabs_api_key: str
    elevenlabs_model: str = "eleven_multilingual_v2"

    runway_api_key: str = ""
    runway_model: str = "gen3a_turbo"

    library_path: str = "./library"
    output_path: str = "./output"


settings = Settings()
