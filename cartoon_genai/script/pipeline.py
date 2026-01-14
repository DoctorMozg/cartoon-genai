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

MAX_ITERATIONS = 5
MIN_CRITIC_SCORE = 8


async def run_script_pipeline(
    ctx: ScriptContext,
    story_bible: StoryBible | None = None,
    character_ids: list[str] | None = None,
    location_ids: list[str] | None = None,
    guest_ids: list[str] | None = None,
) -> ScriptSpec:
    character_ids = character_ids or [c.id for c in ctx.group.characters]
    location_ids = location_ids or [loc.id for loc in ctx.group.locations]
    guest_ids = guest_ids or (
        [g.id for g in ctx.guest_characters] if ctx.guest_characters else None
    )

    script: ScriptSpec | None = None

    for iteration in range(1, MAX_ITERATIONS + 1):
        logger.info("=" * 60)
        logger.info("PIPELINE ITERATION %d/%d", iteration, MAX_ITERATIONS)
        logger.info("=" * 60)

        if ctx.revision_feedback:
            logger.info("REVISION MODE — applying feedback from previous iteration")
            logger.debug("Feedback:\n%s", ctx.revision_feedback)

        logger.info("[WRITER] Generating script...")
        script = await generate_script(ctx)
        logger.info(
            "[WRITER] Generated: '%s' (%d scenes)", script.title, len(script.scenes)
        )

        if story_bible:
            logger.info("[LOREKEEPER] Validating continuity...")
            lorekeeper_ctx = LorekeeperContext(
                script=script,
                story_bible=story_bible,
                character_ids=character_ids,
                location_ids=location_ids,
                guest_ids=guest_ids,
            )
            continuity = await validate_continuity(lorekeeper_ctx)

            if not continuity.is_valid:
                feedback = _format_continuity_feedback(continuity)
                logger.warning(
                    "[LOREKEEPER] REJECTED — %d errors found", len(continuity.errors)
                )
                logger.info("Continuity feedback:\n%s", feedback)
                ctx = _with_revision(ctx, script, feedback)
                continue
            logger.info("[LOREKEEPER] PASSED — no continuity errors")

        logger.info("[CRITIC] Reviewing pacing and density...")
        critic_ctx = CriticContext(
            script=script, mode=ctx.mode, user_prompt=ctx.user_prompt
        )
        critique = await review_script(critic_ctx)

        _log_critique(critique)

        if critique.overall_score >= MIN_CRITIC_SCORE:
            logger.info("[CRITIC] ACCEPTED — score %d/%d", critique.overall_score, 10)
            logger.info("=" * 60)
            logger.info("PIPELINE COMPLETE — script accepted")
            logger.info("=" * 60)
            return script

        feedback = _format_critic_feedback(critique)
        logger.warning(
            "[CRITIC] REJECTED — score %d < %d required",
            critique.overall_score,
            MIN_CRITIC_SCORE,
        )
        logger.info("Critic feedback:\n%s", feedback)
        ctx = _with_revision(ctx, script, feedback)

    logger.warning("=" * 60)
    logger.warning("MAX ITERATIONS REACHED — returning last script")
    logger.warning("=" * 60)
    return script  # type: ignore[return-value]


def _log_critique(critique: CriticReport) -> None:
    logger.info(
        "[CRITIC] Score: %d/10 | Hook: %s | Cliffhanger: %s | Pattern interrupt: %s",
        critique.overall_score,
        "✓" if critique.hook_effective else "✗",
        "✓" if critique.cliffhanger_strong else "✗",
        "✓" if critique.has_pattern_interrupt else "✗",
    )
    if critique.strengths:
        logger.info("[CRITIC] Strengths: %s", ", ".join(critique.strengths))
    if critique.issues:
        logger.info("[CRITIC] Issues: %d found", len(critique.issues))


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
        previous_ending=ctx.previous_ending,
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
