from __future__ import annotations

import logging
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from cartoon_genai.commons.leonardo import get_leonardo_client
from cartoon_genai.groups import Group
from cartoon_genai.groups.storage import get_group_path
from cartoon_genai.scenes.constants import (
    SCENE_HEIGHT,
    SCENE_WIDTH,
    TITLE_CARD_FILENAME,
    TITLE_CARD_NEGATIVE_PROMPT,
)
from cartoon_genai.scenes.validator import generate_with_validation
from cartoon_genai.script.schemas import TitleCard

logger = logging.getLogger(__name__)

TAGLINE_FONT_SIZE = 64
TAGLINE_MARGIN_BOTTOM = 200
TAGLINE_SHADOW_OFFSET = 4


async def generate_title_card_image(
    title_card: TitleCard,
    group: Group,
    output_dir: Path,
) -> Path:
    logger.info("Generating title card image")

    prompt = f"{title_card.visual_prompt}, {group.style.art_direction}"
    output_path = output_dir / TITLE_CARD_FILENAME

    group_path = get_group_path(group.id)
    style_path = group_path / (group.style.mood_style_image or "mood_style.png")

    style_image_id = await _upload_style(style_path)
    style_uuid = group.style.phoenix_style_uuid

    async def generate_fn(gen_prompt: str, negative: str | None) -> bytes:
        client = get_leonardo_client()
        return await client.generate_image(
            prompt=gen_prompt,
            width=SCENE_WIDTH,
            height=SCENE_HEIGHT,
            style_image_id=style_image_id,
            negative_prompt=negative,
            style_uuid=style_uuid,
        )

    result = await generate_with_validation(
        output_path=output_path,
        expanded_prompt=prompt,
        generate_fn=generate_fn,
        negative_prompt=TITLE_CARD_NEGATIVE_PROMPT,
    )

    logger.info("Title card: score=%s, attempt=%d", result.score.value, result.attempt)

    _overlay_tagline(result.path, title_card.tagline)

    return result.path


async def _upload_style(style_path: Path) -> str:
    client = get_leonardo_client()
    return await client.upload_image(style_path)


def _overlay_tagline(image_path: Path, tagline: str) -> None:
    logger.debug("Overlaying tagline: %s", tagline)

    image = Image.open(image_path).convert("RGBA")
    draw = ImageDraw.Draw(image)

    font = _get_font(TAGLINE_FONT_SIZE)

    bbox = draw.textbbox((0, 0), tagline, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    x = (image.width - text_width) // 2
    y = image.height - TAGLINE_MARGIN_BOTTOM - text_height

    shadow_color = (0, 0, 0, 200)
    text_color = (255, 255, 255, 255)

    draw.text(
        (x + TAGLINE_SHADOW_OFFSET, y + TAGLINE_SHADOW_OFFSET),
        tagline,
        font=font,
        fill=shadow_color,
    )
    draw.text((x, y), tagline, font=font, fill=text_color)

    image.save(image_path)
    logger.debug("Tagline overlay complete")


def _get_font(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", size)
    except OSError:
        try:
            return ImageFont.truetype(
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size
            )
        except OSError:
            return ImageFont.load_default()

