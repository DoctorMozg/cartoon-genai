from __future__ import annotations

import os
from typing import Any

from pydantic_ai.models.anthropic import AnthropicModel

from cartoon_genai.settings import settings

MODEL_SETTINGS: dict[str, Any] = {"max_tokens": 32000}


def get_anthropic_model() -> AnthropicModel:
    os.environ["ANTHROPIC_API_KEY"] = settings.anthropic_api_key
    return AnthropicModel(settings.anthropic_model)


def get_model_settings() -> dict[str, Any]:
    return MODEL_SETTINGS.copy()
