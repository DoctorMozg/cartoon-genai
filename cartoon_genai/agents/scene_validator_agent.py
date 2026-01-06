from __future__ import annotations

import io
import logging
from dataclasses import dataclass
from enum import Enum
from functools import cache
from pathlib import Path

from PIL import Image
from pydantic import BaseModel, Field
from pydantic_ai import Agent, BinaryContent
from pydantic_ai.models.anthropic import AnthropicModelSettings

from cartoon_genai.commons.anthropic import get_medium_model
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = render_template("agent_system_scene_validator.j2")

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
        description="List of specific issues found in the image",
    )
    recommended_character_id: str | None = Field(
        default=None,
        description="Character ID to use for reference if wrong person is shown",
    )
    image_description: str = Field(
        default="",
        description="Detailed description of what appears in the image",
    )


@cache
def _get_validator_agent() -> Agent[None, ValidationResult]:
    return Agent(
        model=get_medium_model(),
        system_prompt=SYSTEM_PROMPT,
        output_type=ValidationResult,
        retries=2,
        model_settings=AnthropicModelSettings(
            anthropic_cache_instructions=True,
        ),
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


@dataclass
class PreviousImageDescription:
    scene_id: int
    description: str
    char_ref_id: str | None = None


@dataclass
class ValidationContext:
    image_path: Path
    expanded_prompt: str
    scene_description: str | None = None
    surroundings: str | None = None
    character_description: str | None = None
    previous_attempts: list[PreviousAttempt] | None = None
    is_narrator_scene: bool = False
    previous_images: list[PreviousImageDescription] | None = None
    shot_type: str | None = None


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

    previous_images_data = None
    if ctx.previous_images:
        previous_images_data = [
            {
                "scene_id": p.scene_id,
                "description": p.description,
                "char_ref_id": p.char_ref_id,
            }
            for p in ctx.previous_images
        ]

    user_prompt = render_template(
        "agent_user_scene_validator.j2",
        visual_prompt=ctx.expanded_prompt,
        scene_description=ctx.scene_description,
        surroundings=ctx.surroundings,
        previous_attempts=attempts_data,
        character_description=ctx.character_description,
        is_narrator_scene=ctx.is_narrator_scene,
        previous_images=previous_images_data,
        shot_type=ctx.shot_type,
    )

    image_bytes, media_type = _compress_for_validation(ctx.image_path)
    image_content = BinaryContent(data=image_bytes, media_type=media_type)

    agent = _get_validator_agent()
    result = await agent.run([image_content, user_prompt])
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
