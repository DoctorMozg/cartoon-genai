from __future__ import annotations

import logging
from dataclasses import dataclass

from pydantic import BaseModel, Field
from pydantic_ai import Agent

from cartoon_genai.commons.anthropic import get_anthropic_model, get_model_settings
from cartoon_genai.script.schemas import ScriptSpec
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)


class PacingIssue(BaseModel):
    scene_id: int
    issue_type: str = Field(description="Type: low_tension, predictable, missing_beat, weak_hook")
    description: str
    suggestion: str


class CriticReport(BaseModel):
    overall_score: int = Field(ge=1, le=10, description="1-10 pacing score")
    hook_effective: bool
    cliffhanger_strong: bool
    has_pattern_interrupt: bool
    issues: list[PacingIssue] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    density_suggestions: list[str] = Field(default_factory=list)


@dataclass
class CriticContext:
    script: ScriptSpec
    mode: str
    target_duration_sec: int = 75


def _create_critic_agent() -> Agent[None, CriticReport]:
    model = get_anthropic_model()
    return Agent(
        model=model,
        output_type=CriticReport,
        retries=2,
    )


async def review_script(ctx: CriticContext) -> CriticReport:
    logger.info("Reviewing script pacing: %s", ctx.script.title)

    prompt = render_template(
        "critic.j2",
        script=ctx.script,
        mode=ctx.mode,
        target_duration_sec=ctx.target_duration_sec,
    )

    agent = _create_critic_agent()
    result = await agent.run(prompt, model_settings=get_model_settings())
    report: CriticReport = result.output

    logger.info(
        "Critic review: score=%d, issues=%d, hook=%s, cliffhanger=%s",
        report.overall_score,
        len(report.issues),
        report.hook_effective,
        report.cliffhanger_strong,
    )

    return report
