from __future__ import annotations

import logging

from cartoon_genai.groups import Group

logger = logging.getLogger(__name__)


def expand_prompt(visual_prompt: str, group: Group) -> str:
    if group.style and group.style.art_direction:
        return f"{visual_prompt}, {group.style.art_direction}"
    return visual_prompt
