from __future__ import annotations

import logging
import shutil
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path

from cartoon_genai.agents.scene_validator_agent import (
    MatchScore,
    PreviousAttempt,
    ValidationContext,
    ValidationResult,
    compare_scores,
    get_safe_prompt,
    is_acceptable,
    validate_scene,
)
from cartoon_genai.commons.leonardo import ContentModerationError
from cartoon_genai.scenes.validation_history import ValidationHistoryCollector

logger = logging.getLogger(__name__)

MAX_VALIDATION_RETRIES = 5
MAX_MODERATION_RETRIES = 2
ESCALATION_THRESHOLD = 1
CANDIDATE_PATTERN = "candidate_{:02d}_{}"


def _handle_moderation_error(
    e: ContentModerationError,
    attempt_num: int,
    current_prompt: str,
    history: ValidationHistoryCollector,
    previous_attempts: list[PreviousAttempt],
) -> None:
    history.add_attempt(
        attempt=attempt_num,
        prompt_used=current_prompt,
        score=MatchScore.SCORE_1,
        issues=[f"Content moderation: {e.reason}"],
        prompt_suggestion=None,
        candidate_file="(blocked by moderation)",
    )
    previous_attempts.append(
        PreviousAttempt(
            num=attempt_num,
            prompt=current_prompt,
            score="BLOCKED",
            issues=[f"Content moderation: {e.reason}"],
        )
    )


@dataclass
class GenerationResult:
    path: Path
    score: MatchScore
    attempt: int
    prompt_used: str
    negative_prompt_used: str | None = None


@dataclass
class ValidationCandidate:
    path: Path
    result: ValidationResult
    prompt_used: str


def _select_best_candidate(
    candidates: list[ValidationCandidate],
) -> ValidationCandidate:
    if not candidates:
        msg = "No candidates provided"
        raise ValueError(msg)

    best = candidates[0]
    for candidate in candidates[1:]:
        if compare_scores(candidate.result.match_score, best.result.match_score) >= 0:
            best = candidate
    return best


def _finalize_with_best(
    candidates: list[ValidationCandidate],
    ctx: GenerationContext,
    history: ValidationHistoryCollector,
    current_negative: str | None,
) -> GenerationResult:
    best = _select_best_candidate(candidates)
    best_idx = candidates.index(best) + 1
    logger.info(
        "Selected candidate %d with score %s", best_idx, best.result.match_score.value
    )
    shutil.copy(best.path, ctx.output_path)
    _cleanup_candidates(candidates, ctx.output_path)
    history.finalize(best.result.match_score, best_idx, accepted=False)
    return GenerationResult(
        path=ctx.output_path,
        score=best.result.match_score,
        attempt=best_idx,
        prompt_used=best.prompt_used,
        negative_prompt_used=current_negative,
    )


EscalateFn = Callable[
    [str | None], Awaitable[Callable[[str, str | None], Awaitable[bytes]]]
]


@dataclass
class GenerationContext:
    output_path: Path
    expanded_prompt: str
    generate_fn: Callable[[str, str | None], Awaitable[bytes]]
    negative_prompt: str | None = None
    max_retries: int = MAX_VALIDATION_RETRIES
    scene_description: str | None = None
    character_description: str | None = None
    escalate_fn: EscalateFn | None = None
    is_narrator_scene: bool = False


async def generate_with_validation(ctx: GenerationContext) -> GenerationResult:
    logger.info("Generating with validation: %s", ctx.output_path.name)

    candidates_dir = ctx.output_path.parent
    filename = ctx.output_path.name
    current_prompt = ctx.expanded_prompt
    current_negative = ctx.negative_prompt
    candidates: list[ValidationCandidate] = []
    current_generate_fn = ctx.generate_fn
    escalated = False

    history = ValidationHistoryCollector(
        target_file=str(ctx.output_path),
        original_prompt=ctx.expanded_prompt,
    )

    previous_attempts: list[PreviousAttempt] = []

    moderation_retries = 0

    for attempt_num in range(1, ctx.max_retries + 1):
        logger.info("Generation attempt %d/%d", attempt_num, ctx.max_retries)

        try:
            image_bytes = await current_generate_fn(current_prompt, current_negative)
        except ContentModerationError as e:
            moderation_retries += 1
            logger.warning("Content moderation error: %s", e.reason)
            if moderation_retries >= MAX_MODERATION_RETRIES:
                raise
            _handle_moderation_error(
                e, attempt_num, current_prompt, history, previous_attempts
            )
            current_prompt = await get_safe_prompt(
                original_prompt=ctx.expanded_prompt,
                moderation_error=e.reason,
                previous_attempts=previous_attempts,
            )
            logger.info("LLM suggested safe prompt: %s...", current_prompt[:80])
            continue

        candidate_name = CANDIDATE_PATTERN.format(attempt_num, filename)
        candidate_path = candidates_dir / candidate_name
        candidate_path.write_bytes(image_bytes)
        logger.debug("Saved candidate: %s", candidate_name)

        val_ctx = ValidationContext(
            image_path=candidate_path,
            expanded_prompt=current_prompt,
            scene_description=ctx.scene_description,
            character_description=ctx.character_description,
            previous_attempts=previous_attempts if previous_attempts else None,
            current_negative_prompt=current_negative,
            is_narrator_scene=ctx.is_narrator_scene,
        )
        result = await validate_scene(val_ctx)

        history.add_attempt(
            attempt=attempt_num,
            prompt_used=current_prompt,
            score=result.match_score,
            issues=result.issues,
            prompt_suggestion=result.prompt_suggestion,
            candidate_file=str(candidate_path),
        )

        candidates.append(
            ValidationCandidate(
                path=candidate_path,
                result=result,
                prompt_used=current_prompt,
            )
        )

        previous_attempts.append(
            PreviousAttempt(
                num=attempt_num,
                prompt=current_prompt,
                score=result.match_score.value,
                issues=result.issues,
            )
        )

        if is_acceptable(result.match_score):
            logger.info(
                "Validated on attempt %d with score %s",
                attempt_num,
                result.match_score.value,
            )
            shutil.copy(candidate_path, ctx.output_path)
            _cleanup_candidates(candidates, ctx.output_path)
            history.finalize(result.match_score, attempt_num, accepted=True)
            return GenerationResult(
                path=ctx.output_path,
                score=result.match_score,
                attempt=attempt_num,
                prompt_used=current_prompt,
                negative_prompt_used=current_negative,
            )

        if attempt_num < ctx.max_retries:
            if result.prompt_suggestion:
                current_prompt = result.prompt_suggestion
                logger.info("Using suggested prompt: %s...", current_prompt[:80])
            if result.negative_prompt_suggestion:
                current_negative = result.negative_prompt_suggestion
                logger.info("Using suggested negative: %s...", current_negative[:80])

        logger.warning(
            "Attempt %d failed validation (score=%s)",
            attempt_num,
            result.match_score.value,
        )

        if not escalated and ctx.escalate_fn and attempt_num >= ESCALATION_THRESHOLD:
            char_id = result.recommended_character_id
            logger.info("Escalating: char ref %s", char_id)
            current_generate_fn, escalated = await ctx.escalate_fn(char_id), True

    logger.warning("Max retries (%d) exhausted, selecting best", ctx.max_retries)
    return _finalize_with_best(candidates, ctx, history, current_negative)


def _cleanup_candidates(candidates: list[ValidationCandidate], keep: Path) -> None:
    for candidate in candidates:
        if candidate.path != keep and candidate.path.exists():
            candidate.path.unlink()
            logger.debug("Removed candidate: %s", candidate.path.name)
