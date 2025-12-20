from __future__ import annotations

import logging
from pathlib import Path

from cartoon_genai.agents import generate_group
from cartoon_genai.commons.recraft import (
    ImageGenerationRequest,
    get_recraft_client,
)
from cartoon_genai.groups.schemas import (
    Character,
    Group,
    Location,
)
from cartoon_genai.groups.schemas.group_spec import GroupSpec
from cartoon_genai.groups.storage import (
    get_group_path,
    save_group,
    save_image,
)

logger = logging.getLogger(__name__)


def _spec_to_group(spec: GroupSpec) -> Group:
    characters = [
        Character(
            id=c.id,
            name=c.name,
            description=c.description,
            visual_prompt=c.visual_prompt,
        )
        for c in spec.characters
    ]

    locations = [
        Location(
            id=loc.id,
            name=loc.name,
            description=loc.description,
            visual_prompt=loc.visual_prompt,
        )
        for loc in spec.locations
    ]

    return Group(
        id=spec.id,
        name=spec.name,
        backstory=spec.backstory,  # type: ignore[arg-type]
        style=spec.style,  # type: ignore[arg-type]
        characters=characters,
        locations=locations,
        narrator=spec.narrator,  # type: ignore[arg-type]
    )


async def _generate_entity_image(
    group: Group,
    entity_id: str,
    visual_prompt: str,
) -> str:
    logger.info("Generating image for: %s", entity_id)

    full_prompt = f"{visual_prompt}, {group.style.art_direction}"
    logger.debug("Full prompt: %s", full_prompt)

    client = get_recraft_client()
    request = ImageGenerationRequest(prompt=full_prompt)
    result = client.generate_image(request)

    filename = f"{entity_id}.png"
    image_bytes = client.download_image(result.url)
    save_image(group.id, filename, image_bytes)

    logger.info("Image saved: %s", filename)
    return filename


async def create_group(user_prompt: str) -> Group:
    logger.info("Starting group creation")

    spec = await generate_group(user_prompt)
    logger.info("Group spec generated: %s", spec.id)

    group = _spec_to_group(spec)

    get_group_path(group.id).mkdir(parents=True, exist_ok=True)

    for character in group.characters:
        filename = await _generate_entity_image(
            group,
            character.id,
            character.visual_prompt,
        )
        character.image = filename

    for location in group.locations:
        filename = await _generate_entity_image(
            group,
            location.id,
            location.visual_prompt,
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

