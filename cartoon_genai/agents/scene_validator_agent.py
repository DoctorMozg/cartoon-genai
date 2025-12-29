from __future__ import annotations

import io
import logging
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from PIL import Image
from pydantic import BaseModel, Field
from pydantic_ai import Agent, BinaryContent

from cartoon_genai.commons.anthropic import get_anthropic_model
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)

VALIDATION_MAX_SIZE = 768
VALIDATION_JPEG_QUALITY = 85


class MatchScore(str, Enum):
    SCORE_1 = "1"
    SCORE_2 = "2"
    SCORE_3 = "3"
    SCORE_4 = "4"
    SCORE_5 = "5"
    SCORE_6 = "6"
    SCORE_7 = "7"
    SCORE_8 = "8"
    SCORE_9 = "9"
    SCORE_10 = "10"


SCORE_ORDER = [
    MatchScore.SCORE_1,
    MatchScore.SCORE_2,
    MatchScore.SCORE_3,
    MatchScore.SCORE_4,
    MatchScore.SCORE_5,
    MatchScore.SCORE_6,
    MatchScore.SCORE_7,
    MatchScore.SCORE_8,
    MatchScore.SCORE_9,
    MatchScore.SCORE_10,
]

MIN_ACCEPTABLE_SCORE = MatchScore.SCORE_9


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
    negative_prompt_suggestion: str | None = Field(
        default=None,
        description="Suggested negative prompt to block unwanted elements",
    )
    recommended_character_id: str | None = Field(
        default=None,
        description="Character ID to use for reference if wrong person is shown",
    )


def _create_validator_agent() -> Agent[None, ValidationResult]:
    return Agent(
        model=get_anthropic_model(),
        output_type=ValidationResult,
        retries=2,
    )


def compare_scores(a: MatchScore, b: MatchScore) -> int:
    return SCORE_ORDER.index(a) - SCORE_ORDER.index(b)


def is_acceptable(score: MatchScore) -> bool:
    return compare_scores(score, MIN_ACCEPTABLE_SCORE) >= 0


def _compress_for_validation(image_path: Path) -> tuple[bytes, str]:
    with Image.open(image_path) as original:
        img = original.convert("RGB")

        ratio = VALIDATION_MAX_SIZE / max(img.size)
        if ratio < 1:
            new_size = (int(img.width * ratio), int(img.height * ratio))
            img = img.resize(new_size, Image.Resampling.LANCZOS)
            logger.debug("Resized to %dx%d for validation", *new_size)

        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=VALIDATION_JPEG_QUALITY)
        compressed = buffer.getvalue()

    logger.debug(
        "Compressed: %d KB -> %d KB",
        image_path.stat().st_size // 1024,
        len(compressed) // 1024,
    )
    return compressed, "image/jpeg"


@dataclass
class PreviousAttempt:
    num: int
    prompt: str
    score: str
    issues: list[str]


async def get_safe_prompt(
    original_prompt: str,
    moderation_error: str,
    previous_attempts: list[PreviousAttempt] | None = None,
) -> str:
    logger.info("Getting safe prompt after moderation error")

    attempts_data = None
    if previous_attempts:
        attempts_data = [
            {
                "num": a.num,
                "prompt": a.prompt,
                "score": a.score,
                "issues": a.issues,
            }
            for a in previous_attempts
        ]

    prompt = render_template(
        "scene_validator.j2",
        visual_prompt=original_prompt,
        previous_attempts=attempts_data,
        moderation_error=moderation_error,
    )

    agent = _create_validator_agent()
    result = await agent.run(prompt)
    validation: ValidationResult = result.output

    if validation.prompt_suggestion:
        logger.info("Safe prompt suggestion: %s...", validation.prompt_suggestion[:80])
        return validation.prompt_suggestion

    return original_prompt


@dataclass
class ValidationContext:
    image_path: Path
    expanded_prompt: str
    scene_description: str | None = None
    character_description: str | None = None
    previous_attempts: list[PreviousAttempt] | None = None
    moderation_error: str | None = None
    current_negative_prompt: str | None = None
    is_narrator_scene: bool = False


async def validate_scene(ctx: ValidationContext) -> ValidationResult:
    logger.info("Validating scene image: %s", ctx.image_path.name)

    attempts_data = None
    if ctx.previous_attempts:
        attempts_data = [
            {
                "num": a.num,
                "prompt": a.prompt,
                "score": a.score,
                "issues": a.issues,
            }
            for a in ctx.previous_attempts
        ]

    prompt = render_template(
        "scene_validator.j2",
        visual_prompt=ctx.expanded_prompt,
        scene_description=ctx.scene_description,
        previous_attempts=attempts_data,
        moderation_error=ctx.moderation_error,
        current_negative_prompt=ctx.current_negative_prompt,
        character_description=ctx.character_description,
        is_narrator_scene=ctx.is_narrator_scene,
    )

    image_bytes, media_type = _compress_for_validation(ctx.image_path)
    image_content = BinaryContent(data=image_bytes, media_type=media_type)

    agent = _create_validator_agent()
    result = await agent.run([image_content, prompt])
    validation: ValidationResult = result.output

    logger.info(
        "Validation result: score=%s, issues=%d, has_suggestion=%s",
        validation.match_score.value,
        len(validation.issues),
        validation.prompt_suggestion is not None,
    )

    if validation.issues:
        for issue in validation.issues:
            logger.debug("Issue: %s", issue)

    if validation.prompt_suggestion:
        logger.debug("Prompt suggestion: %s...", validation.prompt_suggestion[:100])

    return validation
