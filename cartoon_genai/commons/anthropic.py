from __future__ import annotations

import os

from pydantic_ai.models.anthropic import AnthropicModel

from cartoon_genai.settings import settings


def _ensure_api_key() -> None:
    os.environ["ANTHROPIC_API_KEY"] = settings.anthropic_api_key


def get_heavy_model() -> AnthropicModel:
    _ensure_api_key()
    return AnthropicModel(settings.anthropic_heavy_model)


def get_medium_model() -> AnthropicModel:
    _ensure_api_key()
    return AnthropicModel(settings.anthropic_medium_model)


def get_light_model() -> AnthropicModel:
    _ensure_api_key()
    return AnthropicModel(settings.anthropic_light_model)
