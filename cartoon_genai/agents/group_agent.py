from __future__ import annotations

import logging

from pydantic_ai import Agent

from cartoon_genai.commons.anthropic import get_anthropic_model
from cartoon_genai.commons.voices import load_voices
from cartoon_genai.groups.schemas import GroupSpec
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)

TEMPLATE_NAME = "group.j2"


def _create_group_agent() -> Agent[None, GroupSpec]:
    model = get_anthropic_model()
    return Agent(
        model=model,
        output_type=GroupSpec,
        retries=3,
    )


async def generate_group(user_prompt: str) -> GroupSpec:
    logger.info("Starting group generation from user prompt")
    logger.debug("User prompt length: %d characters", len(user_prompt))

    voices = load_voices()
    logger.info("Loaded %d voices for character assignment", len(voices))

    system_prompt = render_template(
        TEMPLATE_NAME,
        user_prompt=user_prompt,
        voices=voices,
    )
    logger.debug("System prompt rendered, length: %d characters", len(system_prompt))

    agent = _create_group_agent()

    logger.info("Calling LLM for group generation")
    result = await agent.run(system_prompt)
    group: GroupSpec = result.output

    logger.info(
        "Group generated: id=%s, characters=%d, locations=%d",
        group.id,
        len(group.characters),
        len(group.locations),
    )

    return group
