from __future__ import annotations

import logging

from pydantic_ai import Agent

from cartoon_genai.commons.anthropic import get_anthropic_model
from cartoon_genai.groups import Group
from cartoon_genai.project.schemas import EpisodePlan, GuestCharacter
from cartoon_genai.script.schemas import ScriptSpec
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)


def _create_script_agent() -> Agent[None, ScriptSpec]:
    model = get_anthropic_model()
    return Agent(
        model=model,
        output_type=ScriptSpec,
        retries=3,
    )


async def generate_script(
    group: Group,
    mode: str,
    user_prompt: str,
    episode_plan: EpisodePlan | None = None,
    guest_characters: list[GuestCharacter] | None = None,
    previous_events: list[str] | None = None,
) -> ScriptSpec:
    logger.info("Generating script for group: %s", group.id)

    system_prompt = render_template(
        "script.j2",
        group=group,
        mode=mode,
        user_prompt=user_prompt,
        episode_plan=episode_plan,
        guest_characters=guest_characters or [],
        previous_events=previous_events or [],
    )
    logger.debug("System prompt length: %d chars", len(system_prompt))

    agent = _create_script_agent()
    result = await agent.run(system_prompt)
    script: ScriptSpec = result.output

    logger.info("Script generated: %s (%d scenes)", script.title, len(script.scenes))
    return script

