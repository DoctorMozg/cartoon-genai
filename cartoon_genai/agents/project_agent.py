from __future__ import annotations

import logging

from pydantic_ai import Agent

from cartoon_genai.commons.anthropic import get_anthropic_model
from cartoon_genai.groups import Group
from cartoon_genai.project.schemas import SeriesPlanSpec
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)


def _create_project_agent() -> Agent[None, SeriesPlanSpec]:
    model = get_anthropic_model()
    return Agent(
        model=model,
        output_type=SeriesPlanSpec,
        retries=3,
    )


async def generate_series_plan(group: Group, user_prompt: str) -> SeriesPlanSpec:
    logger.info("Generating series plan for group: %s", group.id)

    system_prompt = render_template(
        "project.j2",
        group=group,
        user_prompt=user_prompt,
    )
    logger.debug("System prompt length: %d chars", len(system_prompt))

    agent = _create_project_agent()
    result = await agent.run(system_prompt)
    plan: SeriesPlanSpec = result.output

    logger.info("Series plan generated: %s (%d episodes)", plan.title, plan.episode_count)
    return plan

