from __future__ import annotations

import logging
from functools import cache

from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModelSettings

from cartoon_genai.commons.anthropic import get_heavy_model
from cartoon_genai.commons.genres import Genre, list_genre_ids
from cartoon_genai.commons.voices import load_voices
from cartoon_genai.groups import Group
from cartoon_genai.project.schemas import SeriesPlanSpec
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = render_template("agent_system_project.j2")


@cache
def _get_project_agent() -> Agent[None, SeriesPlanSpec]:
    return Agent(
        model=get_heavy_model(),
        system_prompt=SYSTEM_PROMPT,
        output_type=SeriesPlanSpec,
        retries=3,
        model_settings=AnthropicModelSettings(
            anthropic_cache_instructions=True,
        ),
    )


async def generate_series_plan(
    group: Group, user_prompt: str, genre: Genre | None = None
) -> SeriesPlanSpec:
    logger.info("Generating series plan for group: %s", group.id)

    voices = load_voices()
    logger.info("Loaded %d voices for guest character assignment", len(voices))

    genre_ids = list_genre_ids() if genre is None else None
    user_message = render_template(
        "agent_user_project.j2",
        group=group,
        user_prompt=user_prompt,
        voices=voices,
        genre=genre,
        genre_ids=genre_ids,
    )
    logger.debug("User prompt length: %d chars", len(user_message))

    agent = _get_project_agent()
    result = await agent.run(user_message)
    plan: SeriesPlanSpec = result.output

    logger.info(
        "Series plan generated: %s (%d episodes)", plan.title, plan.episode_count
    )
    return plan
