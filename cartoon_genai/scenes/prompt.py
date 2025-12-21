from __future__ import annotations

import logging
import re

from cartoon_genai.groups import Group
from cartoon_genai.project.schemas import GuestCharacter

logger = logging.getLogger(__name__)


def expand_prompt(
    visual_prompt: str,
    group: Group,
    guests: list[GuestCharacter] | None = None,
) -> str:
    pattern = r"\{(\w+)\}"

    def replace_ref(match: re.Match[str]) -> str:
        char_id = match.group(1)

        for char in group.characters:
            if char.id == char_id:
                logger.debug("Expanded {%s} to character visual", char_id)
                return char.visual_prompt

        if guests:
            for guest in guests:
                if guest.id == char_id:
                    logger.debug("Expanded {%s} to guest visual", char_id)
                    return guest.visual_prompt

        logger.warning("Character reference not found: {%s}", char_id)
        return match.group(0)

    expanded = re.sub(pattern, replace_ref, visual_prompt)

    if group.style and group.style.art_direction:
        expanded = f"{expanded}, {group.style.art_direction}"

    return expanded

