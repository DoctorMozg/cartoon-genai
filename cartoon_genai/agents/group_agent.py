from __future__ import annotations

import logging
from functools import cache

from pydantic_ai import Agent

from cartoon_genai.agents.planning import CreativePlan, create_plan
from cartoon_genai.commons.anthropic import get_anthropic_model
from cartoon_genai.commons.voices import load_voices
from cartoon_genai.groups.schemas import GroupSpec
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)

TEMPLATE_NAME = "agent_group.j2"


@cache
def _get_group_agent() -> Agent[None, GroupSpec]:
    return Agent(
        model=get_anthropic_model(),
        output_type=GroupSpec,
        retries=3,
    )


async def generate_group(user_prompt: str) -> GroupSpec:
    logger.info("Starting two-pass group generation")
    logger.debug("User prompt length: %d characters", len(user_prompt))

    logger.info("Pass 1: Creating creative plan")
    plan = await create_plan(user_prompt)

    voices = load_voices()
    logger.info("Loaded %d voices for character assignment", len(voices))

    logger.info("Pass 2: Generating group from plan")
    system_prompt = render_template(
        TEMPLATE_NAME,
        user_prompt=user_prompt,
        plan=plan,
        voices=voices,
    )
    logger.debug("System prompt rendered, length: %d characters", len(system_prompt))

    agent = _get_group_agent()
    result = await agent.run(system_prompt)
    group: GroupSpec = result.output

    logger.info(
        "Group generated: id=%s, characters=%d, locations=%d",
        group.id,
        len(group.characters),
        len(group.locations),
    )

    return group


async def generate_group_with_plan(
    user_prompt: str,
    plan: CreativePlan,
) -> GroupSpec:
    logger.info("Generating group from existing plan")

    voices = load_voices()
    system_prompt = render_template(
        TEMPLATE_NAME,
        user_prompt=user_prompt,
        plan=plan,
        voices=voices,
    )

    agent = _get_group_agent()
    result = await agent.run(system_prompt)
    group: GroupSpec = result.output

    return group
