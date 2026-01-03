from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import cache

from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModelSettings

from cartoon_genai.commons.anthropic import get_light_model
from cartoon_genai.groups import Group
from cartoon_genai.script.schemas import TitleCard
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = render_template("agent_system_title_card.j2")


class TitleCardVisualsSpec(BaseModel):
    visual_prompt: str = Field(description="Image prompt for title card, 15-20 words")


@dataclass
class TitleCardContext:
    group: Group
    title_card: TitleCard
    episode_summary: str = ""


@cache
def _get_title_card_agent() -> Agent[None, TitleCardVisualsSpec]:
    return Agent(
        model=get_light_model(),
        system_prompt=SYSTEM_PROMPT,
        output_type=TitleCardVisualsSpec,
        retries=2,
        model_settings=AnthropicModelSettings(
            anthropic_cache_instructions=True,
        ),
    )


async def generate_title_card_visual(ctx: TitleCardContext) -> str:
    logger.info("Generating title card visual prompt")

    user_prompt = render_template(
        "agent_user_title_card.j2",
        group=ctx.group,
        title_card=ctx.title_card,
        episode_summary=ctx.episode_summary,
    )

    agent = _get_title_card_agent()
    result = await agent.run(user_prompt)
    spec: TitleCardVisualsSpec = result.output

    logger.info("Title card visual: %s...", spec.visual_prompt[:50])
    return spec.visual_prompt
