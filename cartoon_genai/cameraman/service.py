from __future__ import annotations

import logging
import shutil
from collections.abc import Awaitable, Callable
from pathlib import Path

from cartoon_genai.agents.cameraman_agent import (
    CameramanContext,
    ValidationFeedback,
    generate_scene_visuals,
)
from cartoon_genai.agents.scene_validator_agent import (
    MatchScore,
    PreviousAttempt,
    ValidationContext,
    is_acceptable,
    validate_scene,
)
from cartoon_genai.cameraman.constants import MAX_GENERATION_RETRIES
from cartoon_genai.cameraman.schemas import EpisodeVisuals, SceneVisuals, ShotType
from cartoon_genai.groups import Group
from cartoon_genai.project.schemas import GuestCharacter
from cartoon_genai.scenes.prompt import expand_prompt
from cartoon_genai.script.schemas import ScriptScene

logger = logging.getLogger(__name__)

ImageGeneratorFn = Callable[[str, str, ShotType, bool, ScriptScene], Awaitable[bytes]]


def _is_better_score(new: MatchScore, old: MatchScore) -> bool:
    order = [
        MatchScore.SCORE_1, MatchScore.SCORE_2, MatchScore.SCORE_3,
        MatchScore.SCORE_4, MatchScore.SCORE_5, MatchScore.SCORE_6,
        MatchScore.SCORE_7, MatchScore.SCORE_8, MatchScore.SCORE_9,
        MatchScore.SCORE_10,
    ]
    return order.index(new) > order.index(old)


async def generate_scene_with_cameraman(
    scene: ScriptScene,
    group: Group,
    all_scenes: list[ScriptScene],
    generate_image_fn: ImageGeneratorFn,
    output_path: Path,
    guests: list[GuestCharacter] | None = None,
    previous_visuals: list[SceneVisuals] | None = None,
    max_retries: int = MAX_GENERATION_RETRIES,
) -> tuple[SceneVisuals, Path]:
    logger.info("Generating scene %d with cameraman", scene.id)

    scene_idx = next(i for i, s in enumerate(all_scenes) if s.id == scene.id)
    previous_scenes = all_scenes[max(0, scene_idx - 3) : scene_idx]
    next_scenes = all_scenes[scene_idx + 1 : scene_idx + 3]

    validation_feedback: ValidationFeedback | None = None
    previous_attempts: list[PreviousAttempt] = []
    best_visuals: SceneVisuals | None = None
    best_score: MatchScore = MatchScore.SCORE_1
    best_path: Path | None = None

    for attempt in range(1, max_retries + 1):
        logger.info("Scene %d: attempt %d/%d", scene.id, attempt, max_retries)

        ctx = CameramanContext(
            group=group,
            scene=scene,
            previous_scenes=previous_scenes,
            next_scenes=next_scenes,
            guests=guests or [],
            previous_visuals=previous_visuals or [],
            validation_feedback=validation_feedback,
        )
        visuals = await generate_scene_visuals(ctx)

        expanded_prompt = expand_prompt(visuals.visual_prompt, group)
        logger.debug("Expanded prompt: %s", expanded_prompt[:100])
        if visuals.negative_prompt:
            logger.debug("Negative prompt: %s", visuals.negative_prompt[:80])

        candidate_path = output_path.parent / f"candidate_{attempt:02d}_{output_path.name}"
        image_bytes = await generate_image_fn(
            expanded_prompt,
            visuals.negative_prompt,
            visuals.shot_type,
            visuals.use_char_ref,
            scene,
        )
        candidate_path.write_bytes(image_bytes)
        logger.debug("Saved candidate: %s", candidate_path.name)

        val_ctx = ValidationContext(
            image_path=candidate_path,
            expanded_prompt=expanded_prompt,
            scene_description=scene.description,
            surroundings=scene.surroundings if scene.surroundings else None,
            previous_attempts=previous_attempts if previous_attempts else None,
        )
        result = await validate_scene(val_ctx)

        logger.info(
            "Scene %d attempt %d: score=%s",
            scene.id,
            attempt,
            result.match_score.value,
        )

        if _is_better_score(result.match_score, best_score):
            best_visuals = visuals
            best_score = result.match_score
            if best_path and best_path.exists():
                best_path.unlink()
            best_path = candidate_path
        else:
            candidate_path.unlink()

        if is_acceptable(result.match_score):
            if best_path:
                shutil.copy(best_path, output_path)
                best_path.unlink()
            logger.info("Scene %d validated successfully", scene.id)
            return visuals, output_path

        previous_attempts.append(
            PreviousAttempt(
                num=attempt,
                prompt=visuals.visual_prompt,
                score=result.match_score.value,
                issues=result.issues,
            )
        )
        validation_feedback = ValidationFeedback(
            score=result.match_score.value,
            issues=result.issues,
            previous_prompt=visuals.visual_prompt,
            previous_negative_prompt=visuals.negative_prompt,
        )

    logger.warning("Scene %d: max retries reached, using best attempt", scene.id)
    if best_path and best_visuals:
        shutil.copy(best_path, output_path)
        best_path.unlink()
        return best_visuals, output_path

    msg = f"Scene {scene.id}: no valid image generated"
    raise RuntimeError(msg)


async def generate_episode_visuals(
    scenes: list[ScriptScene],
    group: Group,
    generate_image_fn: ImageGeneratorFn,
    output_dir: Path,
    guests: list[GuestCharacter] | None = None,
    episode_number: int | None = None,
) -> EpisodeVisuals:
    logger.info("Generating visuals for %d scenes", len(scenes))

    scene_visuals: list[SceneVisuals] = []

    for scene in scenes:
        output_path = output_dir / f"scene_{scene.id:03d}.png"
        if output_path.exists():
            logger.info("Scene %d image exists, skipping", scene.id)
            continue

        visuals, _ = await generate_scene_with_cameraman(
            scene=scene,
            group=group,
            all_scenes=scenes,
            generate_image_fn=generate_image_fn,
            output_path=output_path,
            guests=guests,
            previous_visuals=scene_visuals,
        )
        scene_visuals.append(visuals)

    return EpisodeVisuals(
        episode_number=episode_number,
        scenes=scene_visuals,
    )
