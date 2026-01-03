from __future__ import annotations

import logging
from functools import cache

from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModelSettings

from cartoon_genai.agents.planning import CreativePlan, create_plan
from cartoon_genai.commons.anthropic import get_heavy_model
from cartoon_genai.commons.voices import load_voices
from cartoon_genai.groups.schemas import GroupSpec
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = render_template("agent_system_group.j2")


@cache
def _get_group_agent() -> Agent[None, GroupSpec]:
    return Agent(
        model=get_heavy_model(),
        system_prompt=SYSTEM_PROMPT,
        output_type=GroupSpec,
        retries=3,
        model_settings=AnthropicModelSettings(
            anthropic_cache_instructions=True,
        ),
    )


async def generate_group(user_prompt: str) -> GroupSpec:
    logger.info("Starting two-pass group generation")
    logger.debug("User prompt length: %d characters", len(user_prompt))

    logger.info("Pass 1: Creating creative plan")
    plan = await create_plan(user_prompt)

    voices = load_voices()
    logger.info("Loaded %d voices for character assignment", len(voices))

    logger.info("Pass 2: Generating group from plan")
    user_message = render_template(
        "agent_user_group.j2",
        user_prompt=user_prompt,
        plan=plan,
        voices=voices,
    )
    logger.debug("User prompt rendered, length: %d characters", len(user_message))

    agent = _get_group_agent()
    result = await agent.run(user_message)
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
    user_message = render_template(
        "agent_user_group.j2",
        user_prompt=user_prompt,
        plan=plan,
        voices=voices,
    )

    agent = _get_group_agent()
    result = await agent.run(user_message)
    group: GroupSpec = result.output

    return group
