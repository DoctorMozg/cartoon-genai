from __future__ import annotations

import logging

from cartoon_genai.agents import (
    ContinuityReport,
    CriticContext,
    CriticReport,
    LorekeeperContext,
    ScriptContext,
    generate_script,
    review_script,
    validate_continuity,
)
from cartoon_genai.project.schemas import StoryBible
from cartoon_genai.script.schemas.script_spec import ScriptSpec

logger = logging.getLogger(__name__)

MAX_ITERATIONS = 3
MIN_CRITIC_SCORE = 7


async def run_script_pipeline(
    ctx: ScriptContext,
    story_bible: StoryBible | None = None,
    character_ids: list[str] | None = None,
    location_ids: list[str] | None = None,
) -> ScriptSpec:
    character_ids = character_ids or [c.id for c in ctx.group.characters]
    location_ids = location_ids or [loc.id for loc in ctx.group.locations]

    script: ScriptSpec | None = None

    for iteration in range(1, MAX_ITERATIONS + 1):
        logger.info("Script pipeline iteration %d/%d", iteration, MAX_ITERATIONS)

        script = await generate_script(ctx)

        if story_bible:
            lorekeeper_ctx = LorekeeperContext(
                script=script,
                story_bible=story_bible,
                character_ids=character_ids,
                location_ids=location_ids,
            )
            continuity = await validate_continuity(lorekeeper_ctx)

            if not continuity.is_valid:
                logger.warning("Continuity errors: %d", len(continuity.errors))
                ctx = _with_revision(
                    ctx, script, _format_continuity_feedback(continuity)
                )
                continue

        critic_ctx = CriticContext(script=script, mode=ctx.mode)
        critique = await review_script(critic_ctx)

        if critique.overall_score >= MIN_CRITIC_SCORE:
            logger.info("Script accepted: score=%d", critique.overall_score)
            return script

        logger.warning(
            "Script score %d < %d, revising", critique.overall_score, MIN_CRITIC_SCORE
        )
        ctx = _with_revision(ctx, script, _format_critic_feedback(critique))

    logger.warning("Max iterations reached, returning last script")
    return script  # type: ignore[return-value]


def _with_revision(
    ctx: ScriptContext,
    script: ScriptSpec,
    feedback: str,
) -> ScriptContext:
    return ScriptContext(
        group=ctx.group,
        mode=ctx.mode,
        user_prompt=ctx.user_prompt,
        episode_plan=ctx.episode_plan,
        guest_characters=ctx.guest_characters,
        previous_events=ctx.previous_events,
        genre=ctx.genre,
        face_slap=ctx.face_slap,
        irony_gaps=ctx.irony_gaps,
        previous_script=script,
        revision_feedback=feedback,
    )


def _format_continuity_feedback(continuity: ContinuityReport) -> str:
    lines = ["Fix these CONTINUITY ERRORS:"]
    for e in continuity.errors:
        scene_ref = f"Scene {e.scene_id}: " if e.scene_id else ""
        lines.append(f"- [{e.error_type}] {scene_ref}{e.description}")
        if e.suggestion:
            lines.append(f"  → {e.suggestion}")
    return "\n".join(lines)


def _format_critic_feedback(critique: CriticReport) -> str:
    lines = [f"PACING SCORE: {critique.overall_score}/10 — needs improvement"]

    if critique.issues:
        lines.append("\nFix these issues:")
        for i in critique.issues:
            lines.append(f"- Scene {i.scene_id} [{i.issue_type}]: {i.description}")
            if i.suggestion:
                lines.append(f"  → {i.suggestion}")

    if critique.density_suggestions:
        lines.append("\nSuggestions for density:")
        lines.extend(f"- {s}" for s in critique.density_suggestions)

    if not critique.hook_effective:
        lines.append("\n⚠️ Hook is weak — make first scene stop the scroll")

    if not critique.cliffhanger_strong:
        lines.append("\n⚠️ Cliffhanger is weak — end with a stronger hook")

    return "\n".join(lines)
