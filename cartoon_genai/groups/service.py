from __future__ import annotations

import logging
from pathlib import Path

from cartoon_genai.agents import generate_group
from cartoon_genai.commons.leonardo import get_leonardo_client
from cartoon_genai.groups.constants import (
    CHARACTER_NEGATIVE_PROMPT,
    CHARACTER_PROMPT_SUFFIX,
    CHARACTER_STYLE_IMAGE,
    LOCATION_NEGATIVE_PROMPT,
    LOCATION_PROMPT_SUFFIX,
    LOCATION_STYLE_IMAGE,
    MOOD_STYLE_IMAGE,
)
from cartoon_genai.groups.schemas import (
    POV,
    Backstory,
    Character,
    CharacterVoiceSettings,
    Group,
    Location,
    Motif,
    Narrator,
    Style,
    Theme,
)
from cartoon_genai.groups.schemas.group_spec import GroupSpec
from cartoon_genai.groups.storage import (
    get_group_path,
    load_group,
    save_group,
)
from cartoon_genai.scenes.constants import SCENE_HEIGHT, SCENE_WIDTH
from cartoon_genai.scenes.validator import GenerationContext, generate_with_validation

logger = logging.getLogger(__name__)


def _spec_to_group(spec: GroupSpec) -> Group:
    characters = [
        Character(
            id=c.id,
            name=c.name,
            description=c.description,
            visual_prompt=c.visual_prompt,
            signature=c.signature,
            want=c.want,
            need=c.need,
            voice_id=c.voice_id,
            voice_settings=(
                CharacterVoiceSettings(**c.voice_settings.model_dump())
                if c.voice_settings
                else None
            ),
        )
        for c in spec.characters
    ]

    locations = [
        Location(
            id=loc.id,
            name=loc.name,
            description=loc.description,
            visual_prompt=loc.visual_prompt,
            ambient_prompt=loc.ambient_prompt,
        )
        for loc in spec.locations
    ]

    return Group(
        id=spec.id,
        name=spec.name,
        mode=spec.mode,
        central_question=spec.central_question,
        theme=Theme(**spec.theme.model_dump()),
        pov=POV(**spec.pov.model_dump()),
        backstory=Backstory(**spec.backstory.model_dump()),
        style=Style(**spec.style.model_dump()),
        characters=characters,
        locations=locations,
        motifs=Motif(**spec.motifs.model_dump()) if spec.motifs else None,
        narrator=Narrator(**spec.narrator.model_dump()) if spec.narrator else None,
        music_prompt=spec.music_prompt,
    )


async def _generate_entity_image(
    group: Group,
    entity_id: str,
    visual_prompt: str,
    negative_prompt: str | None = None,
    style_image_id: str | None = None,
) -> str:
    logger.info("Generating image for: %s", entity_id)

    full_prompt = f"{visual_prompt}, {group.style.art_direction}"
    logger.debug("Full prompt: %s", full_prompt)

    group_path = get_group_path(group.id)
    filename = f"{entity_id}.png"
    output_path = group_path / filename
    style_uuid = group.style.phoenix_style_uuid

    async def generate_fn(prompt: str, negative: str | None) -> bytes:
        client = get_leonardo_client()
        return await client.generate_image(
            prompt=prompt,
            width=SCENE_WIDTH,
            height=SCENE_HEIGHT,
            style_image_id=style_image_id,
            negative_prompt=negative,
            style_uuid=style_uuid,
        )

    gen_ctx = GenerationContext(
        output_path=output_path,
        expanded_prompt=full_prompt,
        generate_fn=generate_fn,
        negative_prompt=negative_prompt,
    )
    result = await generate_with_validation(gen_ctx)

    logger.info(
        "Entity %s complete: score=%s, attempt=%d",
        entity_id,
        result.score.value,
        result.attempt,
    )
    return filename


async def _generate_style_image(
    group: Group,
    prompt: str,
    filename: str,
    style_image_id: str | None = None,
) -> str:
    logger.info("Generating style image: %s", filename)

    group_path = get_group_path(group.id)
    output_path = group_path / filename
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
    )
    result = await generate_with_validation(gen_ctx)

    logger.info(
        "Style %s complete: score=%s, attempt=%d",
        filename,
        result.score.value,
        result.attempt,
    )

    client = get_leonardo_client()
    uploaded_id = await client.upload_image(output_path)
    logger.info("Style uploaded: %s -> %s", filename, uploaded_id)

    return uploaded_id


async def create_group(user_prompt: str) -> Group:
    logger.info("Starting group creation")

    spec = await generate_group(user_prompt)
    logger.info("Group spec generated: %s", spec.id)

    group = _spec_to_group(spec)
    group_path = get_group_path(group.id)
    group_path.mkdir(parents=True, exist_ok=True)

    mood_style_id = await _generate_style_image(
        group,
        group.style.mood_reference,
        MOOD_STYLE_IMAGE,
    )
    group.style.mood_style_image = MOOD_STYLE_IMAGE

    character_style_id = await _generate_style_image(
        group,
        group.style.character_reference,
        CHARACTER_STYLE_IMAGE,
        style_image_id=mood_style_id,
    )
    group.style.character_style_image = CHARACTER_STYLE_IMAGE

    location_style_id = await _generate_style_image(
        group,
        group.style.location_reference,
        LOCATION_STYLE_IMAGE,
        style_image_id=mood_style_id,
    )
    group.style.location_style_image = LOCATION_STYLE_IMAGE

    for character in group.characters:
        char_prompt = f"{character.visual_prompt}, {CHARACTER_PROMPT_SUFFIX}"
        filename = await _generate_entity_image(
            group,
            character.id,
            char_prompt,
            negative_prompt=CHARACTER_NEGATIVE_PROMPT,
            style_image_id=character_style_id,
        )
        character.image = filename

    for location in group.locations:
        loc_prompt = f"{location.visual_prompt}, {LOCATION_PROMPT_SUFFIX}"
        filename = await _generate_entity_image(
            group,
            location.id,
            loc_prompt,
            negative_prompt=LOCATION_NEGATIVE_PROMPT,
            style_image_id=location_style_id,
        )
        location.image = filename

    save_group(group)
    logger.info("Group creation complete: %s", group.id)

    return group


def read_prompt_file(prompt_path: Path) -> str:
    logger.debug("Reading prompt file: %s", prompt_path)

    content = prompt_path.read_text().strip()
    logger.info("Prompt loaded: %d characters", len(content))

    return content


async def _get_style_image_id(group_path: Path, filename: str) -> str | None:
    ref_image = group_path / filename
    if not ref_image.exists():
        logger.warning("Style image not found: %s", filename)
        return None

    client = get_leonardo_client()
    uploaded_id = await client.upload_image(ref_image)
    logger.info("Style uploaded from %s: %s", filename, uploaded_id)
    return uploaded_id


async def regenerate_entity(
    group_id: str,
    entity_id: str,
    use_style: bool = True,
) -> str:
    logger.info("Regenerating entity: %s in group: %s", entity_id, group_id)

    group = load_group(group_id)
    group_path = get_group_path(group_id)

    character = next((c for c in group.characters if c.id == entity_id), None)
    if character:
        style_image_id = None
        if use_style:
            style_image_id = await _get_style_image_id(
                group_path, CHARACTER_STYLE_IMAGE
            )
        char_prompt = f"{character.visual_prompt}, {CHARACTER_PROMPT_SUFFIX}"
        return await _generate_entity_image(
            group,
            character.id,
            char_prompt,
            negative_prompt=CHARACTER_NEGATIVE_PROMPT,
            style_image_id=style_image_id,
        )

    location = next((loc for loc in group.locations if loc.id == entity_id), None)
    if location:
        style_image_id = None
        if use_style:
            style_image_id = await _get_style_image_id(group_path, LOCATION_STYLE_IMAGE)
        loc_prompt = f"{location.visual_prompt}, {LOCATION_PROMPT_SUFFIX}"
        return await _generate_entity_image(
            group,
            location.id,
            loc_prompt,
            negative_prompt=LOCATION_NEGATIVE_PROMPT,
            style_image_id=style_image_id,
        )

    mood_style_id = await _get_style_image_id(group_path, MOOD_STYLE_IMAGE)

    if entity_id == "mood_style":
        await _generate_style_image(
            group,
            group.style.mood_reference,
            MOOD_STYLE_IMAGE,
        )
        return MOOD_STYLE_IMAGE

    if entity_id == "character_style":
        await _generate_style_image(
            group,
            group.style.character_reference,
            CHARACTER_STYLE_IMAGE,
            style_image_id=mood_style_id,
        )
        return CHARACTER_STYLE_IMAGE

    if entity_id == "location_style":
        await _generate_style_image(
            group,
            group.style.location_reference,
            LOCATION_STYLE_IMAGE,
            style_image_id=mood_style_id,
        )
        return LOCATION_STYLE_IMAGE

    msg = f"Entity not found: {entity_id}"
    raise ValueError(msg)
