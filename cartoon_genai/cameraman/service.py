from __future__ import annotations

import logging
import shutil
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path

from cartoon_genai.agents.cameraman_agent import (
    CameramanContext,
    generate_scene_visuals,
)
from cartoon_genai.agents.prompt_fixer_agent import (
    PreviousAttempt as FixerPreviousAttempt,
)
from cartoon_genai.agents.prompt_fixer_agent import (
    PromptFixerContext,
    fix_prompt,
)
from cartoon_genai.agents.scene_validator_agent import (
    MatchScore,
    PreviousAttempt,
    PreviousImageDescription,
    ValidationContext,
    is_acceptable,
    validate_scene,
)
from cartoon_genai.cameraman.constants import (
    MAX_ABSOLUTE_RETRIES,
    MAX_GENERATION_RETRIES,
    MIN_SCORE_FOR_RETRY,
)
from cartoon_genai.cameraman.schemas import EpisodeVisuals, SceneVisuals, ShotType
from cartoon_genai.groups import Group
from cartoon_genai.project.schemas import GuestCharacter
from cartoon_genai.scenes.prompt import expand_prompt
from cartoon_genai.scenes.validation_history import ValidationHistoryCollector
from cartoon_genai.script.schemas import ScriptScene

logger = logging.getLogger(__name__)

ImageGeneratorFn = Callable[
    [str, ShotType, bool, float, float, ScriptScene], Awaitable[bytes]
]


def _get_character_description(
    scene: ScriptScene,
    group: Group,
    guests: list[GuestCharacter] | None,
) -> tuple[str | None, bool]:
    if not hasattr(scene, "character"):
        return None, False

    char_id = scene.character
    if char_id == "narrator":
        descriptions = [f"[{c.id}] {c.name}: {c.description}" for c in group.characters]
        if guests:
            descriptions.extend(f"[{g.id}] {g.name}: {g.description}" for g in guests)
        return "\n".join(descriptions), True

    for char in group.characters:
        if char.id == char_id:
            return f"[{char.id}] {char.name}: {char.description}", False

    if guests:
        for guest in guests:
            if guest.id == char_id:
                return f"[{guest.id}] {guest.name}: {guest.description}", False

    return None, False


def _get_previous_images(
    previous_visuals: list[SceneVisuals] | None,
) -> list[PreviousImageDescription] | None:
    if not previous_visuals:
        return None

    result = [
        PreviousImageDescription(vis.scene_id, vis.image_description, vis.char_ref_id)
        for vis in previous_visuals
        if vis.image_description
    ]
    return result if result else None


@dataclass
class GenerationAttempt:
    visuals: SceneVisuals
    path: Path
    score: MatchScore
    image_description: str = ""


@dataclass
class SceneGenerationContext:
    scene: ScriptScene
    group: Group
    all_scenes: list[ScriptScene]
    generate_image_fn: ImageGeneratorFn
    output_path: Path
    guests: list[GuestCharacter] | None = None
    previous_visuals: list[SceneVisuals] | None = None
    max_retries: int = MAX_GENERATION_RETRIES


@dataclass
class _RetryState:
    visuals: SceneVisuals | None
    fixer_attempts: list[FixerPreviousAttempt]
    meaningful_retries: int
    previous_scenes: list[ScriptScene]
    next_scenes: list[ScriptScene]


async def _get_or_fix_visuals(
    ctx: SceneGenerationContext, state: _RetryState
) -> tuple[SceneVisuals, str]:
    if state.visuals is None or not state.fixer_attempts:
        cam_ctx = CameramanContext(
            group=ctx.group,
            scene=ctx.scene,
            previous_scenes=state.previous_scenes,
            next_scenes=state.next_scenes,
            guests=ctx.guests or [],
            previous_visuals=ctx.previous_visuals or [],
            validation_feedback=None,
        )
        visuals = await generate_scene_visuals(cam_ctx)
        return visuals, visuals.visual_prompt

    last = state.fixer_attempts[-1]
    fixer_ctx = PromptFixerContext(
        scene_brief=state.visuals.scene_brief,
        previous_prompt=last.prompt,
        shot_type=state.visuals.shot_type,
        use_char_ref=state.visuals.use_char_ref,
        char_ref_id=state.visuals.char_ref_id,
        char_ref_power=state.visuals.char_ref_power,
        style_weight=state.visuals.style_weight,
        score=last.score,
        issues=last.issues,
        attempt_num=state.meaningful_retries + 1,
        max_attempts=ctx.max_retries,
        previous_attempts=state.fixer_attempts,
    )
    fixed = await fix_prompt(fixer_ctx)
    visuals = state.visuals.model_copy(
        update={
            "visual_prompt": fixed.visual_prompt,
            "char_ref_power": fixed.char_ref_power,
            "use_char_ref": fixed.use_char_ref,
            "style_weight": fixed.style_weight,
        }
    )
    return visuals, visuals.visual_prompt


async def generate_scene_with_cameraman(
    ctx: SceneGenerationContext,
) -> tuple[SceneVisuals, Path]:
    scene = ctx.scene
    logger.info("Generating scene %d with cameraman", scene.id)

    scene_idx = next(i for i, s in enumerate(ctx.all_scenes) if s.id == scene.id)
    previous_scenes = ctx.all_scenes[max(0, scene_idx - 3) : scene_idx]
    next_scenes = ctx.all_scenes[scene_idx + 1 : scene_idx + 3]

    char_desc, is_narrator = _get_character_description(scene, ctx.group, ctx.guests)

    previous_attempts: list[PreviousAttempt] = []
    fixer_attempts: list[FixerPreviousAttempt] = []
    attempts: list[GenerationAttempt] = []
    history = ValidationHistoryCollector(str(ctx.output_path), "cameraman")

    visuals: SceneVisuals | None = None
    meaningful_retries = 0

    for attempt in range(1, MAX_ABSOLUTE_RETRIES + 1):
        logger.info(
            "Scene %d: attempt %d (retries=%d/%d)",
            scene.id,
            attempt,
            meaningful_retries,
            ctx.max_retries,
        )

        state = _RetryState(
            visuals, fixer_attempts, meaningful_retries, previous_scenes, next_scenes
        )
        visuals, current_prompt = await _get_or_fix_visuals(ctx, state)

        expanded_prompt = expand_prompt(current_prompt, ctx.group)
        logger.debug("Expanded prompt: %s", expanded_prompt[:100])

        candidate_path = (
            ctx.output_path.parent / f"candidate_{attempt:02d}_{ctx.output_path.name}"
        )
        image_bytes = await ctx.generate_image_fn(
            expanded_prompt,
            visuals.shot_type,
            visuals.use_char_ref,
            visuals.char_ref_power,
            visuals.style_weight,
            scene,
        )
        candidate_path.write_bytes(image_bytes)
        logger.debug("Saved candidate: %s", candidate_path.name)

        previous_images = (
            _get_previous_images(ctx.previous_visuals) if attempt == 1 else None
        )
        val_ctx = ValidationContext(
            image_path=candidate_path,
            expanded_prompt=expanded_prompt,
            scene_description=scene.description,
            surroundings=scene.surroundings if scene.surroundings else None,
            character_description=char_desc,
            previous_attempts=previous_attempts if previous_attempts else None,
            is_narrator_scene=is_narrator,
            previous_images=previous_images,
            shot_type=visuals.shot_type,
        )
        result = await validate_scene(val_ctx)

        logger.info(
            "Scene %d attempt %d: score=%s",
            scene.id,
            attempt,
            result.match_score.value,
        )

        attempts.append(
            GenerationAttempt(
                visuals, candidate_path, result.match_score, result.image_description
            )
        )

        history.add_attempt(
            attempt=attempt,
            prompt_used=current_prompt,
            score=result.match_score,
            issues=result.issues,
            candidate_file=str(candidate_path),
        )

        if is_acceptable(result.match_score):
            logger.info("Scene %d validated successfully", scene.id)
            history.finalize(result.match_score, attempt, accepted=True)
            return _finalize_best(attempts, ctx.output_path)

        previous_attempts.append(
            PreviousAttempt(
                num=attempt,
                prompt=current_prompt,
                score=result.match_score.value,
                issues=result.issues,
            )
        )

        score_value = int(result.match_score.value)
        if score_value >= MIN_SCORE_FOR_RETRY:
            meaningful_retries += 1
            fixer_attempts.append(
                FixerPreviousAttempt(
                    num=attempt,
                    prompt=current_prompt,
                    score=result.match_score.value,
                    issues=result.issues,
                )
            )
            logger.debug("Meaningful retry %d/%d", meaningful_retries, ctx.max_retries)
        else:
            logger.debug(
                "Score %s < %d, not counting as retry",
                result.match_score.value,
                MIN_SCORE_FOR_RETRY,
            )

        if meaningful_retries >= ctx.max_retries:
            logger.warning("Scene %d: max retries reached", scene.id)
            break

    logger.warning("Scene %d: max attempts reached, using best", scene.id)
    best = max(attempts, key=lambda a: SCORE_ORDER.index(a.score))
    best_idx = attempts.index(best) + 1
    history.finalize(best.score, best_idx, accepted=False)
    return _finalize_best(attempts, ctx.output_path)


def _finalize_best(
    attempts: list[GenerationAttempt], output_path: Path
) -> tuple[SceneVisuals, Path]:
    if not attempts:
        msg = "No generation attempts available"
        raise RuntimeError(msg)

    best = max(attempts, key=lambda a: SCORE_ORDER.index(a.score))
    shutil.copy(best.path, output_path)

    for attempt in attempts:
        if attempt.path.exists():
            attempt.path.unlink()

    visuals = best.visuals.model_copy(
        update={"image_description": best.image_description}
    )
    logger.info("Selected best attempt with score %s", best.score.value)
    return visuals, output_path


SCORE_ORDER = [
    MatchScore.SCORE_1,
    MatchScore.SCORE_2,
    MatchScore.SCORE_3,
    MatchScore.SCORE_4,
    MatchScore.SCORE_5,
    MatchScore.SCORE_6,
    MatchScore.SCORE_7,
    MatchScore.SCORE_8,
    MatchScore.SCORE_9,
    MatchScore.SCORE_10,
]


@dataclass
class EpisodeGenerationContext:
    scenes: list[ScriptScene]
    group: Group
    generate_image_fn: ImageGeneratorFn
    output_dir: Path
    guests: list[GuestCharacter] | None = None
    episode_number: int | None = None


async def generate_episode_visuals(ctx: EpisodeGenerationContext) -> EpisodeVisuals:
    logger.info("Generating visuals for %d scenes", len(ctx.scenes))

    scene_visuals: list[SceneVisuals] = []

    for scene in ctx.scenes:
        output_path = ctx.output_dir / f"scene_{scene.id:03d}.png"
        if output_path.exists():
            logger.info("Scene %d image exists, skipping", scene.id)
            continue

        gen_ctx = SceneGenerationContext(
            scene=scene,
            group=ctx.group,
            all_scenes=ctx.scenes,
            generate_image_fn=ctx.generate_image_fn,
            output_path=output_path,
            guests=ctx.guests,
            previous_visuals=scene_visuals,
        )
        visuals, _ = await generate_scene_with_cameraman(gen_ctx)
        scene_visuals.append(visuals)

        if not output_path.exists():
            logger.error("Scene %d: image file missing after generation", scene.id)

    return EpisodeVisuals(
        episode_number=ctx.episode_number,
        scenes=scene_visuals,
    )
