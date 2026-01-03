from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import cache

from pydantic import BaseModel, Field
from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModelSettings

from cartoon_genai.commons.anthropic import get_medium_model
from cartoon_genai.project.schemas import StoryBible
from cartoon_genai.project.schemas.story_bible import EpisodeEvent, IronyGap, OpenLoop
from cartoon_genai.script.schemas.script_spec import ScriptSpec
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = render_template("agent_system_bible_updater.j2")


class LoopUpdate(BaseModel):
    id: str = Field(description="Unique ID for the loop")
    description: str = Field(description="What question/mystery is opened")
    is_major: bool = Field(default=False, description="Major (arc) or minor (scene)?")
    closes_in: int | None = Field(
        default=None, description="Estimated episode when loop closes (null if unknown)"
    )


class EpisodeAnalysis(BaseModel):
    summary: str = Field(description="One-line summary of what happened")
    loops_opened: list[LoopUpdate] = Field(
        default_factory=list, description="New questions raised"
    )
    loops_closed: list[str] = Field(
        default_factory=list, description="IDs of loops resolved"
    )
    secrets_revealed: list[str] = Field(
        default_factory=list, description="What audience learned"
    )
    irony_gaps_created: list[IronyGap] = Field(
        default_factory=list, description="New irony gaps"
    )
    irony_gaps_resolved: list[str] = Field(
        default_factory=list, description="IDs of irony gaps resolved"
    )


@dataclass
class BibleUpdaterContext:
    script: ScriptSpec
    story_bible: StoryBible
    episode_num: int


@cache
def _get_bible_updater_agent() -> Agent[None, EpisodeAnalysis]:
    return Agent(
        model=get_medium_model(),
        system_prompt=SYSTEM_PROMPT,
        output_type=EpisodeAnalysis,
        retries=2,
        model_settings=AnthropicModelSettings(
            anthropic_cache_instructions=True,
        ),
    )


async def analyze_episode(ctx: BibleUpdaterContext) -> EpisodeAnalysis:
    logger.info("Analyzing episode %d for story bible update", ctx.episode_num)

    user_prompt = render_template(
        "agent_user_bible_updater.j2",
        script=ctx.script,
        episode_num=ctx.episode_num,
        open_loops=ctx.story_bible.get_open_loops(),
        irony_gaps=ctx.story_bible.get_active_irony_gaps(),
    )

    agent = _get_bible_updater_agent()
    result = await agent.run(user_prompt)
    analysis: EpisodeAnalysis = result.output

    logger.info(
        "Episode analysis: %d loops opened, %d closed, %d secrets",
        len(analysis.loops_opened),
        len(analysis.loops_closed),
        len(analysis.secrets_revealed),
    )

    return analysis


def update_story_bible(
    story_bible: StoryBible,
    episode_num: int,
    analysis: EpisodeAnalysis,
) -> None:
    for loop in analysis.loops_opened:
        new_loop = OpenLoop(
            id=loop.id,
            description=loop.description,
            opened_in=episode_num,
            closes_in=loop.closes_in,
        )
        if loop.is_major:
            story_bible.open_loops.major.append(new_loop)
        else:
            story_bible.open_loops.minor.append(new_loop)
        logger.debug("Opened loop: %s (closes ep %s)", loop.id, loop.closes_in)

    for loop_id in analysis.loops_closed:
        for existing_loop in (
            story_bible.open_loops.major + story_bible.open_loops.minor
        ):
            if existing_loop.id == loop_id:
                existing_loop.status = "closed"
                logger.debug("Closed loop: %s", loop_id)
                break

    for gap in analysis.irony_gaps_created:
        story_bible.irony_gaps.append(gap)
        logger.debug("Created irony gap: %s", gap.id)

    for gap_id in analysis.irony_gaps_resolved:
        for gap in story_bible.irony_gaps:
            if gap.id == gap_id:
                gap.protagonist_knows = True
                logger.debug("Resolved irony gap: %s", gap_id)
                break

    story_bible.current_episode = episode_num
    story_bible.episode_events.append(
        EpisodeEvent(
            episode=episode_num,
            summary=analysis.summary,
            loops_opened=[loop.id for loop in analysis.loops_opened],
            loops_closed=analysis.loops_closed,
            secrets_revealed=analysis.secrets_revealed,
        )
    )

    logger.info("Story bible updated for episode %d", episode_num)
