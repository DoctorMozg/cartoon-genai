from __future__ import annotations

from pydantic_ai.models.anthropic import AnthropicModel

from cartoon_genai.settings import settings


def get_anthropic_model() -> AnthropicModel:
    return AnthropicModel(
        settings.anthropic_model,
        api_key=settings.anthropic_api_key,
    )
