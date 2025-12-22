from __future__ import annotations

import base64
import logging
import os
from enum import Enum
from pathlib import Path

from pydantic import BaseModel, Field
from pydantic_ai import Agent, BinaryContent
from pydantic_ai.models.anthropic import AnthropicModel

from cartoon_genai.settings import settings
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)


class MatchScore(str, Enum):
    VERY_LOW = "VERY_LOW"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    VERY_HIGH = "VERY_HIGH"


SCORE_ORDER = [
    MatchScore.VERY_LOW,
    MatchScore.LOW,
    MatchScore.MEDIUM,
    MatchScore.HIGH,
    MatchScore.VERY_HIGH,
]


class ValidationResult(BaseModel):
    match_score: MatchScore = Field(description="How well the image matches the prompt")
    issues: list[str] = Field(
        default_factory=list,
        description="List of issues found in the image",
    )
    prompt_suggestion: str | None = Field(
        default=None,
        description="Suggested prompt modification for better results",
    )


def _get_validation_model() -> AnthropicModel:
    os.environ["ANTHROPIC_API_KEY"] = settings.anthropic_api_key
    return AnthropicModel(settings.anthropic_validation_model)


def _create_validator_agent() -> Agent[None, ValidationResult]:
    model = _get_validation_model()
    return Agent(
        model=model,
        output_type=ValidationResult,
        retries=2,
    )


def is_acceptable(score: MatchScore) -> bool:
    return score in (MatchScore.HIGH, MatchScore.VERY_HIGH)


def compare_scores(a: MatchScore, b: MatchScore) -> int:
    return SCORE_ORDER.index(a) - SCORE_ORDER.index(b)


async def validate_scene(
    image_path: Path,
    expanded_prompt: str,
) -> ValidationResult:
    logger.info("Validating scene image: %s", image_path.name)

    prompt = render_template(
        "scene_validator.j2",
        visual_prompt=expanded_prompt,
    )

    image_data = base64.standard_b64encode(image_path.read_bytes()).decode()
    image_content = BinaryContent(data=image_data, media_type="image/png")

    agent = _create_validator_agent()
    result = await agent.run([image_content, prompt])
    validation: ValidationResult = result.output

    logger.info(
        "Validation result: score=%s, issues=%d",
        validation.match_score.value,
        len(validation.issues),
    )

    if validation.issues:
        for issue in validation.issues:
            logger.debug("Issue: %s", issue)

    return validation
