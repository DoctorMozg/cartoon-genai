from __future__ import annotations

import os

from pydantic_ai.models.anthropic import AnthropicModel

from cartoon_genai.settings import settings


def get_anthropic_model() -> AnthropicModel:
    os.environ["ANTHROPIC_API_KEY"] = settings.anthropic_api_key
    return AnthropicModel(settings.anthropic_model)


def basic_anthropic_model() -> AnthropicModel:
    os.environ["ANTHROPIC_API_KEY"] = settings.anthropic_api_key
    return AnthropicModel(settings.anthropic_base_model)
