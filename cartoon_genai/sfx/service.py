from __future__ import annotations

import io
import logging
from pathlib import Path

from pydub import AudioSegment

from cartoon_genai.commons.elevenlabs import get_elevenlabs_client
from cartoon_genai.sfx.constants import SFX_EXT
from cartoon_genai.sfx.schemas import SfxLibrary, SoundEffect
from cartoon_genai.sfx.storage import get_sfx_library_path, save_sfx_library

logger = logging.getLogger(__name__)


def _build_prompt(effect: SoundEffect, style_prefix: str) -> str:
    if style_prefix:
        return f"{style_prefix}, {effect.prompt}"
    return effect.prompt


def generate_effect(
    effect: SoundEffect,
    style_prefix: str,
    output_dir: Path,
) -> Path:
    prompt = _build_prompt(effect, style_prefix)
    logger.info("Generating SFX: %s (%.1fs)", effect.id, effect.duration)
    logger.debug("Prompt: %s", prompt)

    client = get_elevenlabs_client()
    audio_bytes = client.generate_sfx(prompt=prompt, duration_seconds=effect.duration)

    audio = AudioSegment.from_mp3(io.BytesIO(audio_bytes))
    output_path = output_dir / f"{effect.id}{SFX_EXT}"
    audio.export(str(output_path), format="wav")

    logger.info("Saved SFX: %s (%d ms)", output_path.name, len(audio))
    return output_path


def generate_library(library: SfxLibrary, force: bool = False) -> int:
    library_dir = get_sfx_library_path(library.id).parent
    library_dir.mkdir(parents=True, exist_ok=True)

    generated = 0
    for effect in library.effects:
        output_path = library_dir / f"{effect.id}{SFX_EXT}"

        if output_path.exists() and not force:
            logger.debug("SFX exists, skipping: %s", effect.id)
            effect.audio_file = f"{effect.id}{SFX_EXT}"
            continue

        generate_effect(effect, library.style_prefix, library_dir)
        effect.audio_file = f"{effect.id}{SFX_EXT}"
        generated += 1

    save_sfx_library(library)
    logger.info(
        "Generated %d/%d effects for %s", generated, len(library.effects), library.id
    )
    return generated


def get_effect_path(library: SfxLibrary, effect_id: str) -> Path | None:
    library_dir = get_sfx_library_path(library.id).parent

    for effect in library.effects:
        if effect.id == effect_id and effect.audio_file:
            path = library_dir / effect.audio_file
            if path.exists():
                return path
    return None


def load_effect_audio(library: SfxLibrary, effect_id: str) -> AudioSegment | None:
    path = get_effect_path(library, effect_id)
    if path:
        logger.debug("Loading SFX from library: %s", effect_id)
        return AudioSegment.from_wav(str(path))
    return None
