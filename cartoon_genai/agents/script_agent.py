from __future__ import annotations

import logging
from dataclasses import dataclass, field
from functools import cache

from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModelSettings

from cartoon_genai.commons.anthropic import get_heavy_model
from cartoon_genai.commons.genres import Genre
from cartoon_genai.groups import Group
from cartoon_genai.project.schemas import (
    EpisodePlan,
    FaceSlap,
    GuestCharacter,
    IronyGap,
)
from cartoon_genai.script.schemas import ScriptScene, ScriptSpec
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = render_template("agent_system_script.j2")


@dataclass
class ScriptContext:
    group: Group
    mode: str
    user_prompt: str
    episode_plan: EpisodePlan | None = None
    guest_characters: list[GuestCharacter] = field(default_factory=list)
    previous_events: list[str] = field(default_factory=list)
    previous_ending: list[ScriptScene] = field(default_factory=list)
    genre: Genre | None = None
    face_slap: FaceSlap | None = None
    irony_gaps: list[IronyGap] = field(default_factory=list)
    previous_script: ScriptSpec | None = None
    revision_feedback: str | None = None


@cache
def _get_script_agent() -> Agent[None, ScriptSpec]:
    return Agent(
        model=get_heavy_model(),
        system_prompt=SYSTEM_PROMPT,
        output_type=ScriptSpec,
        retries=3,
        model_settings=AnthropicModelSettings(
            anthropic_cache_instructions=True,
        ),
    )


async def generate_script(ctx: ScriptContext) -> ScriptSpec:
    logger.info("Generating script for group: %s", ctx.group.id)

    user_prompt = render_template(
        "agent_user_script.j2",
        group=ctx.group,
        mode=ctx.mode,
        user_prompt=ctx.user_prompt,
        episode_plan=ctx.episode_plan,
        guest_characters=ctx.guest_characters,
        previous_events=ctx.previous_events,
        previous_ending=ctx.previous_ending,
        genre=ctx.genre,
        face_slap=ctx.face_slap,
        irony_gaps=ctx.irony_gaps,
        previous_script=ctx.previous_script,
        revision_feedback=ctx.revision_feedback,
    )
    logger.debug("User prompt length: %d chars", len(user_prompt))

    agent = _get_script_agent()
    result = await agent.run(user_prompt, model_settings={"max_tokens": 16384})
    script: ScriptSpec = result.output

    logger.info("Script generated: %s (%d scenes)", script.title, len(script.scenes))
    return script
