from __future__ import annotations

import logging
from dataclasses import dataclass, field
from functools import cache

from pydantic import BaseModel, Field
from pydantic_ai import Agent

from cartoon_genai.cameraman.schemas import ShotType
from cartoon_genai.commons.anthropic import get_light_model
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = render_template("agent_system_prompt_fixer.j2")


class FixedPromptSpec(BaseModel):
    visual_prompt: str = Field(description="Fixed image generation prompt, 15-20 words")
    char_ref_power: float = Field(
        description="Reference strength 0.2-0.55, reduce on later attempts"
    )
    use_char_ref: bool = Field(
        description="Whether to use character reference, can disable on final attempts"
    )
    style_weight: float = Field(
        default=0.35,
        description="Style weight 0.2-0.5, increase for environment-only shots",
    )


class FixedEntityPrompt(BaseModel):
    prompt: str = Field(description="Fixed image generation prompt, 15-25 words")


@dataclass
class PreviousAttempt:
    num: int
    prompt: str
    score: str
    issues: list[str]


@dataclass
class PromptFixerContext:
    scene_brief: str
    previous_prompt: str
    shot_type: ShotType
    use_char_ref: bool
    char_ref_id: str | None
    char_ref_power: float
    style_weight: float
    score: str
    issues: list[str]
    attempt_num: int
    max_attempts: int
    previous_attempts: list[PreviousAttempt] = field(default_factory=list)


@cache
def _get_prompt_fixer_agent() -> Agent[None, FixedPromptSpec]:
    return Agent(
        model=get_light_model(),
        system_prompt=SYSTEM_PROMPT,
        output_type=FixedPromptSpec,
        retries=2,
    )


async def fix_prompt(ctx: PromptFixerContext) -> FixedPromptSpec:
    logger.info("Fixing prompt after score %s (attempt %d)", ctx.score, ctx.attempt_num)

    user_message = render_template(
        "agent_user_prompt_fixer.j2",
        scene_brief=ctx.scene_brief,
        previous_prompt=ctx.previous_prompt,
        shot_type=ctx.shot_type,
        use_char_ref=ctx.use_char_ref,
        char_ref_id=ctx.char_ref_id,
        char_ref_power=ctx.char_ref_power,
        style_weight=ctx.style_weight,
        score=ctx.score,
        issues=ctx.issues,
        attempt_num=ctx.attempt_num,
        max_attempts=ctx.max_attempts,
        previous_attempts=ctx.previous_attempts,
    )

    agent = _get_prompt_fixer_agent()
    result = await agent.run(user_message)
    fixed: FixedPromptSpec = result.output

    logger.info(
        "Fixed: %s (char_power=%.2f, style=%.2f, use_ref=%s)",
        fixed.visual_prompt[:50],
        fixed.char_ref_power,
        fixed.style_weight,
        fixed.use_char_ref,
    )
    return fixed


@cache
def _get_entity_prompt_fixer_agent() -> Agent[None, FixedEntityPrompt]:
    system_prompt = render_template("agent_system_entity_prompt_fixer.j2")
    return Agent(
        model=get_light_model(),
        system_prompt=system_prompt,
        output_type=FixedEntityPrompt,
        retries=2,
    )


async def fix_entity_prompt(
    current_prompt: str,
    issues: list[str],
    attempt_num: int,
) -> str:
    logger.info("Fixing entity prompt (attempt %d)", attempt_num)
    logger.debug("Issues: %s", issues)

    user_message = render_template(
        "agent_user_entity_prompt_fixer.j2",
        current_prompt=current_prompt,
        issues=issues,
        attempt_num=attempt_num,
    )

    agent = _get_entity_prompt_fixer_agent()
    result = await agent.run(user_message)
    fixed: FixedEntityPrompt = result.output

    logger.info("Fixed entity prompt: %s", fixed.prompt[:60])
    return str(fixed.prompt)
