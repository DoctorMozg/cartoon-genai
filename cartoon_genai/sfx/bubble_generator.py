from __future__ import annotations

import logging
from pathlib import Path

from cartoon_genai.agents.sfx_validator_agent import validate_sfx_bubble
from cartoon_genai.commons.leonardo import get_leonardo_client
from cartoon_genai.sfx.background import process_bubble_transparency
from cartoon_genai.sfx.schemas import SfxLibrary, SfxStyle
from cartoon_genai.sfx.storage import save_sfx_library
from cartoon_genai.sfx.validation_history import BubbleHistoryCollector

logger = logging.getLogger(__name__)

BUBBLE_SIZE = (768, 768)
MAX_RETRIES = 3
CANDIDATE_PATTERN = "candidate_{:02d}_{}"

STYLE_PROMPTS: dict[SfxStyle, str] = {
    "explosion": "jagged star burst, red orange yellow, motion lines",
    "impact": "sharp angular burst, white gray, speed lines, dynamic",
    "whoosh": "curved motion lines, blue white gradient, wind swoosh",
    "scream": "jagged edges, red black, distorted, frightening",
    "whisper": "soft gray, faded edges, quiet, subtle",
    "electric": "zigzag lightning, yellow blue sparks",
    "splash": "blue white, wavy edges, droplets",
    "crack": "fracture lines, gray black, sharp edges",
    "thud": "bold block letters, brown gray, solid",
    "creak": "wavy distorted text, brown orange, wooden texture",
    "ambient": "soft diffused text, muted colors, atmospheric",
}


def _build_bubble_prompt(text: str, style: SfxStyle, art_direction: str) -> str:
    style_desc = STYLE_PROMPTS.get(style, STYLE_PROMPTS["impact"])
    return (
        f'Comic book sound effect bubble with the single word "{text.upper()}" '
        f"written once only, do not repeat the text, "
        f"bold 3D letters with {style_desc}, thick black outline, "
        f"solid lime green (#00FF00) background only, no patterns, "
        f"centered with wide margins on all sides, element not touching any edge, "
        f"{art_direction}"
    )


async def _generate_single_bubble(prompt: str) -> bytes:
    client = get_leonardo_client()
    return await client.generate_image(
        prompt=prompt,
        width=BUBBLE_SIZE[0],
        height=BUBBLE_SIZE[1],
    )


async def generate_bubble_with_validation(
    output_path: Path,
    text: str,
    style: SfxStyle,
    art_direction: str,
) -> bool:
    logger.info("Generating bubble with validation: %s", text)

    candidates_dir = output_path.parent
    filename = output_path.name
    current_prompt = _build_bubble_prompt(text, style, art_direction)

    history = BubbleHistoryCollector(
        effect_id=output_path.stem.replace("_bubble", ""),
        expected_text=text,
        style=style,
    )

    for attempt_num in range(1, MAX_RETRIES + 1):
        logger.info("Bubble generation attempt %d/%d", attempt_num, MAX_RETRIES)

        image_bytes = await _generate_single_bubble(current_prompt)

        candidate_name = CANDIDATE_PATTERN.format(attempt_num, filename)
        candidate_path = candidates_dir / candidate_name
        candidate_path.write_bytes(image_bytes)
        logger.debug("Saved candidate: %s", candidate_name)

        result = await validate_sfx_bubble(candidate_path, text, style)

        history.add_attempt(
            attempt=attempt_num,
            prompt_used=current_prompt,
            overall_pass=result.overall_pass,
            text_matches=result.text_matches,
            detected_text=result.detected_text,
            issues=result.issues,
            prompt_suggestion=result.prompt_suggestion,
            candidate_file=str(candidate_path),
        )

        if result.overall_pass:
            logger.info("Validated on attempt %d", attempt_num)
            _finalize_bubble(candidate_path, output_path)
            _cleanup_candidates(candidates_dir, filename, output_path)
            history.finalize(final_pass=True, final_attempt=attempt_num)
            return True

        if attempt_num < MAX_RETRIES and result.prompt_suggestion:
            current_prompt = result.prompt_suggestion
            logger.info("Using suggested prompt: %s...", current_prompt[:80])

        logger.warning("Attempt %d failed validation", attempt_num)

    logger.warning("Max retries exhausted, using last candidate")
    candidate_name = CANDIDATE_PATTERN.format(MAX_RETRIES, filename)
    last_candidate = candidates_dir / candidate_name
    _finalize_bubble(last_candidate, output_path)
    _cleanup_candidates(candidates_dir, filename, output_path)
    history.finalize(final_pass=False, final_attempt=MAX_RETRIES)
    return False


def _finalize_bubble(candidate_path: Path, output_path: Path) -> None:
    candidate_path.rename(output_path)
    process_bubble_transparency(output_path)
    logger.debug("Finalized bubble: %s", output_path.name)


def _cleanup_candidates(candidates_dir: Path, filename: str, keep: Path) -> None:
    for i in range(1, MAX_RETRIES + 1):
        candidate_name = CANDIDATE_PATTERN.format(i, filename)
        candidate_path = candidates_dir / candidate_name
        if candidate_path.exists() and candidate_path != keep:
            candidate_path.unlink()
            logger.debug("Removed candidate: %s", candidate_name)


async def generate_library_bubbles(
    library: SfxLibrary,
    output_dir: Path,
    force: bool = False,
) -> int:
    output_dir.mkdir(parents=True, exist_ok=True)
    art_direction = library.bubble_style.art_direction

    generated = 0
    for effect in library.effects:
        bubble_filename = f"{effect.id}_bubble.png"
        output_path = output_dir / bubble_filename

        if output_path.exists() and not force:
            logger.debug("Bubble exists, skipping: %s", effect.id)
            effect.bubble_file = bubble_filename
            continue

        passed = await generate_bubble_with_validation(
            output_path=output_path,
            text=effect.id.upper().replace("_", " "),
            style=effect.style,
            art_direction=art_direction,
        )

        effect.bubble_file = bubble_filename
        generated += 1
        status = "✓" if passed else "⚠"
        logger.info("%s Generated bubble: %s", status, bubble_filename)

    save_sfx_library(library)
    logger.info("Generated %d/%d bubbles", generated, len(library.effects))
    return generated
