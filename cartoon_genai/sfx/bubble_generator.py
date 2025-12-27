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
    "explosion": "red orange yellow gradient, compact explosion shape behind text",
    "impact": "white with black shadow, angular shape, dynamic perspective",
    "whoosh": "blue white gradient, italic slant, motion blur effect",
    "scream": "red with black outline, distorted jagged letters",
    "whisper": "soft gray, faded edges, quiet subtle",
    "electric": "yellow with blue sparks, zigzag accent",
    "splash": "blue white, wavy shape behind text",
    "crack": "gray black, fracture lines on letters",
    "thud": "brown gray, bold block letters, solid heavy",
    "creak": "brown orange, wavy distorted text",
    "ambient": "muted colors, soft diffused edges",
}


def _build_bubble_prompt(text: str, style: SfxStyle, art_direction: str) -> str:
    style_desc = STYLE_PROMPTS.get(style, STYLE_PROMPTS["impact"])
    return (
        f'Single comic book sound effect: the word "{text.upper()}" only once, '
        f"large bold 3D letters, {style_desc}, thick black outline, "
        f"compact floating design at 60% of canvas size, "
        f"solid flat lime green (#00FF00) background filling entire image, "
        f"generous empty green margins on all sides, nothing touches image edges, "
        f"{art_direction}"
    )


async def _generate_single_bubble(prompt: str) -> bytes:
    client = get_leonardo_client()
    return await client.generate_image(
        prompt=prompt,
        width=BUBBLE_SIZE[0],
        height=BUBBLE_SIZE[1],
    )


def _is_text_duplicated(detected: str, expected: str) -> bool:
    detected_upper = detected.upper().replace("!", "").replace(" ", "")
    expected_upper = expected.upper().replace("!", "")
    if detected_upper.count(expected_upper) > 1:
        return True
    words = detected.upper().split()
    if len(words) > 1:
        return True
    return len(detected_upper) > len(expected_upper) * 1.5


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

    attempt_num = 0
    generation_num = 0
    max_generations = MAX_RETRIES * 2

    while attempt_num < MAX_RETRIES and generation_num < max_generations:
        generation_num += 1
        logger.info(
            "Bubble generation %d (attempt %d/%d)",
            generation_num,
            attempt_num + 1,
            MAX_RETRIES,
        )

        image_bytes = await _generate_single_bubble(current_prompt)

        candidate_name = CANDIDATE_PATTERN.format(generation_num, filename)
        candidate_path = candidates_dir / candidate_name
        candidate_path.write_bytes(image_bytes)
        logger.debug("Saved candidate: %s", candidate_name)

        result = await validate_sfx_bubble(candidate_path, text, style)

        is_duplicate = _is_text_duplicated(result.detected_text, text)

        history.add_attempt(
            attempt=generation_num,
            prompt_used=current_prompt,
            overall_pass=result.overall_pass and not is_duplicate,
            text_matches=result.text_matches,
            detected_text=result.detected_text,
            issues=result.issues,
            prompt_suggestion=result.prompt_suggestion,
            candidate_file=str(candidate_path),
        )

        if is_duplicate:
            logger.warning(
                "Text duplicated (%s), regenerating without counting retry",
                result.detected_text,
            )
            current_prompt = _build_bubble_prompt(text, style, art_direction)
            continue

        if result.overall_pass:
            logger.info("Validated on generation %d", generation_num)
            _finalize_bubble(candidate_path, output_path)
            _cleanup_candidates(candidates_dir, filename, output_path)
            history.finalize(final_pass=True, final_attempt=generation_num)
            return True

        attempt_num += 1

        if result.prompt_suggestion:
            current_prompt = result.prompt_suggestion
            logger.info("Using suggested prompt: %s...", current_prompt[:80])

        logger.warning("Attempt %d failed validation", attempt_num)

    logger.warning("Max retries exhausted, using last candidate")
    candidate_name = CANDIDATE_PATTERN.format(generation_num, filename)
    last_candidate = candidates_dir / candidate_name
    _finalize_bubble(last_candidate, output_path)
    _cleanup_candidates(candidates_dir, filename, output_path)
    history.finalize(final_pass=False, final_attempt=generation_num)
    return False


def _finalize_bubble(candidate_path: Path, output_path: Path) -> None:
    candidate_path.rename(output_path)
    process_bubble_transparency(output_path)
    logger.debug("Finalized bubble: %s", output_path.name)


def _cleanup_candidates(candidates_dir: Path, filename: str, keep: Path) -> None:
    for i in range(1, MAX_RETRIES * 2 + 1):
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
