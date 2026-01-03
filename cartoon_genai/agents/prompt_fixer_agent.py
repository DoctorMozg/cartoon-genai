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


class FixedPromptSpec(BaseModel):
    visual_prompt: str = Field(description="Fixed image generation prompt, 15-20 words")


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
    score: str
    issues: list[str]
    previous_attempts: list[PreviousAttempt] = field(default_factory=list)


@cache
def _get_prompt_fixer_agent() -> Agent[None, FixedPromptSpec]:
    return Agent(
        model=get_light_model(),
        output_type=FixedPromptSpec,
        retries=2,
    )


async def fix_prompt(ctx: PromptFixerContext) -> str:
    logger.info("Fixing prompt after score %s", ctx.score)

    prompt = render_template(
        "agent_prompt_fixer.j2",
        scene_brief=ctx.scene_brief,
        previous_prompt=ctx.previous_prompt,
        shot_type=ctx.shot_type,
        use_char_ref=ctx.use_char_ref,
        char_ref_id=ctx.char_ref_id,
        char_ref_power=ctx.char_ref_power,
        score=ctx.score,
        issues=ctx.issues,
        previous_attempts=ctx.previous_attempts,
    )

    agent = _get_prompt_fixer_agent()
    result = await agent.run(prompt)
    fixed: FixedPromptSpec = result.output

    logger.info("Fixed prompt: %s", fixed.visual_prompt[:50])
    return fixed.visual_prompt
