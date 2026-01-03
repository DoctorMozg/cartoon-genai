from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import cache

from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModelSettings

from cartoon_genai.commons.anthropic import get_medium_model
from cartoon_genai.project.schemas import StoryBible
from cartoon_genai.script.schemas import ScriptSpec
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = render_template("agent_system_lorekeeper.j2")


class ContinuityError(BaseModel):
    scene_id: int | None = None
    error_type: str = Field(
        description="Type: character, location, timeline, loop, secret"
    )
    description: str
    suggestion: str


class ContinuityReport(BaseModel):
    is_valid: bool
    errors: list[ContinuityError] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


@dataclass
class LorekeeperContext:
    script: ScriptSpec
    story_bible: StoryBible
    character_ids: list[str]
    location_ids: list[str]
    guest_ids: list[str] | None = None


@cache
def _get_lorekeeper_agent() -> Agent[None, ContinuityReport]:
    return Agent(
        model=get_medium_model(),
        system_prompt=SYSTEM_PROMPT,
        output_type=ContinuityReport,
        retries=2,
        model_settings=AnthropicModelSettings(
            anthropic_cache_instructions=True,
        ),
    )


async def validate_continuity(ctx: LorekeeperContext) -> ContinuityReport:
    logger.info("Validating continuity for script: %s", ctx.script.title)

    user_prompt = render_template(
        "agent_user_lorekeeper.j2",
        script=ctx.script,
        current_episode=ctx.story_bible.current_episode,
        genre=ctx.story_bible.genre,
        character_states=ctx.story_bible.character_states,
        open_loops=ctx.story_bible.get_open_loops(),
        irony_gaps=ctx.story_bible.get_active_irony_gaps(),
        episode_events=ctx.story_bible.episode_events,
        character_ids=ctx.character_ids,
        location_ids=ctx.location_ids,
        guest_ids=ctx.guest_ids,
    )

    agent = _get_lorekeeper_agent()
    result = await agent.run(user_prompt)
    report: ContinuityReport = result.output

    if report.is_valid:
        logger.info("Continuity validation passed")
    else:
        logger.warning("Continuity issues found: %d errors", len(report.errors))

    return report
