from __future__ import annotations

import io
import logging
import os
from pathlib import Path

from PIL import Image
from pydantic import BaseModel, Field
from pydantic_ai import Agent, BinaryContent
from pydantic_ai.models.anthropic import AnthropicModel

from cartoon_genai.settings import settings
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)

VALIDATION_MAX_SIZE = 512
VALIDATION_JPEG_QUALITY = 85


class SfxValidationResult(BaseModel):
    text_readable: bool = Field(description="Is the SFX text clearly readable?")
    text_matches: bool = Field(description="Does the text match the expected SFX?")
    detected_text: str = Field(description="What text is visible in the image")
    style_consistent: bool = Field(description="Is the style comic-book appropriate?")
    background_removable: bool = Field(
        description="Does the image have a solid green background for removal?"
    )
    no_border_intersection: bool = Field(
        description="Is the graphic fully contained with margins, not touching edges?"
    )
    suitable_for_overlay: bool = Field(
        description="Can this be overlaid on video (clear subject, minimal artifacts)?"
    )
    issues: list[str] = Field(default_factory=list)
    prompt_suggestion: str | None = Field(
        default=None, description="Improved prompt if issues found"
    )
    overall_pass: bool = Field(description="Overall validation pass/fail")


def _get_validation_model() -> AnthropicModel:
    os.environ["ANTHROPIC_API_KEY"] = settings.anthropic_api_key
    return AnthropicModel(settings.anthropic_validation_model)


def _create_sfx_validator_agent() -> Agent[None, SfxValidationResult]:
    model = _get_validation_model()
    return Agent(
        model=model,
        output_type=SfxValidationResult,
        retries=2,
    )


def _compress_for_validation(image_path: Path) -> tuple[bytes, str]:
    with Image.open(image_path) as original:
        img = original.convert("RGB")

        ratio = VALIDATION_MAX_SIZE / max(img.size)
        if ratio < 1:
            new_size = (int(img.width * ratio), int(img.height * ratio))
            img = img.resize(new_size, Image.Resampling.LANCZOS)

        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=VALIDATION_JPEG_QUALITY)
        return buffer.getvalue(), "image/jpeg"


async def validate_sfx_bubble(
    image_path: Path,
    expected_text: str,
    style: str,
) -> SfxValidationResult:
    logger.info(
        "Validating SFX bubble: %s (expected: %s)", image_path.name, expected_text
    )

    prompt = render_template(
        "sfx_validator.j2",
        expected_text=expected_text,
        style=style,
    )

    image_bytes, media_type = _compress_for_validation(image_path)
    image_content = BinaryContent(data=image_bytes, media_type=media_type)

    agent = _create_sfx_validator_agent()
    result = await agent.run([image_content, prompt])
    validation: SfxValidationResult = result.output

    logger.info(
        "SFX validation: pass=%s, text=%s, detected=%s",
        validation.overall_pass,
        validation.text_matches,
        validation.detected_text,
    )

    if validation.issues:
        for issue in validation.issues:
            logger.debug("Issue: %s", issue)

    return validation
