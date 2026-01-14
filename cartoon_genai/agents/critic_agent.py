from __future__ import annotations

import logging
from dataclasses import dataclass
from functools import cache

from pydantic_ai import Agent
from pydantic_ai.models.anthropic import AnthropicModelSettings

from cartoon_genai.agents.schemas.critic import CriticReport, PacingIssue
from cartoon_genai.commons.anthropic import get_medium_model
from cartoon_genai.script.critic_history import save_critic_history
from cartoon_genai.script.schemas import ScriptSpec
from cartoon_genai.templates import render_template

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = render_template("agent_system_critic.j2")

__all__ = [
    "CriticContext",
    "CriticReport",
    "PacingIssue",
    "review_script",
]


@dataclass
class CriticContext:
    script: ScriptSpec
    mode: str
    user_prompt: str
    target_duration_sec: int = 75


@cache
def _get_critic_agent() -> Agent[None, CriticReport]:
    return Agent(
        model=get_medium_model(),
        system_prompt=SYSTEM_PROMPT,
        output_type=CriticReport,
        retries=2,
        model_settings=AnthropicModelSettings(
            anthropic_cache_instructions=True,
        ),
    )


async def review_script(ctx: CriticContext) -> CriticReport:
    logger.info("Reviewing script pacing: %s", ctx.script.title)

    prompt = render_template(
        "agent_user_critic.j2",
        script=ctx.script,
        mode=ctx.mode,
        user_prompt=ctx.user_prompt,
        target_duration_sec=ctx.target_duration_sec,
    )

    agent = _get_critic_agent()
    result = await agent.run(prompt)
    report: CriticReport = result.output

    logger.info(
        "Critic review: score=%d, issues=%d, hook=%s, cliffhanger=%s",
        report.overall_score,
        len(report.issues),
        report.hook_effective,
        report.cliffhanger_strong,
    )

    save_critic_history(report, ctx.script.title, ctx.mode)

    return report
