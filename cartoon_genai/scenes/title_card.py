from __future__ import annotations

import logging
from pathlib import Path

from cartoon_genai.agents.title_card_agent import (
    TitleCardContext,
    generate_title_card_visual,
)
from cartoon_genai.commons.leonardo import get_leonardo_client
from cartoon_genai.groups import Group
from cartoon_genai.groups.storage import get_group_path
from cartoon_genai.scenes.constants import (
    SCENE_HEIGHT,
    SCENE_WIDTH,
    TITLE_CARD_FILENAME,
    TITLE_CARD_NEGATIVE_PROMPT,
)
from cartoon_genai.scenes.validator import GenerationContext, generate_with_validation
from cartoon_genai.script.schemas import TitleCard

logger = logging.getLogger(__name__)


async def generate_title_card_image(
    title_card: TitleCard,
    group: Group,
    output_dir: Path,
    episode_summary: str = "",
) -> Path:
    output_path = output_dir / TITLE_CARD_FILENAME

    if output_path.exists():
        logger.info("Title card already exists, skipping: %s", output_path)
        return output_path

    logger.info("Generating title card image")

    ctx = TitleCardContext(
        group=group,
        title_card=title_card,
        episode_summary=episode_summary,
    )
    visual_prompt = await generate_title_card_visual(ctx)
    prompt = f"{visual_prompt}, {group.style.art_direction}"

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

    gen_ctx = GenerationContext(
        output_path=output_path,
        expanded_prompt=prompt,
        generate_fn=generate_fn,
        negative_prompt=TITLE_CARD_NEGATIVE_PROMPT,
    )
    result = await generate_with_validation(gen_ctx)

    logger.info("Title card: score=%s, attempt=%d", result.score.value, result.attempt)

    return result.path


async def _upload_style(style_path: Path) -> str:
    client = get_leonardo_client()
    return await client.upload_image(style_path)
