from __future__ import annotations

import logging
from pathlib import Path
from tempfile import NamedTemporaryFile

from moviepy import AudioFileClip
from pydub import AudioSegment

from cartoon_genai.audio.constants import SFX_BLEED_MS

logger = logging.getLogger(__name__)


def blend_with_prev_sfx(
    audio_path: Path,
    prev_sfx_path: Path | None,
) -> tuple[AudioFileClip, Path | None]:
    if prev_sfx_path is None or not prev_sfx_path.exists():
        return AudioFileClip(str(audio_path)), None

    current = AudioSegment.from_wav(str(audio_path))
    prev_sfx = AudioSegment.from_wav(str(prev_sfx_path))

    bleed_ms = min(SFX_BLEED_MS, len(prev_sfx), len(current))
    sfx_tail = prev_sfx[-bleed_ms:].fade_out(bleed_ms)

    blended = current.overlay(sfx_tail, position=0)

    temp = NamedTemporaryFile(suffix=".wav", delete=False)
    blended.export(temp.name, format="wav")
    temp.close()

    logger.debug(
        "Blended %dms of SFX from %s into %s",
        bleed_ms,
        prev_sfx_path.name,
        audio_path.name,
    )

    return AudioFileClip(temp.name), Path(temp.name)


def cleanup_temp_files(temp_files: list[Path]) -> None:
    for temp_path in temp_files:
        try:
            temp_path.unlink()
        except OSError:
            logger.warning("Failed to cleanup temp file: %s", temp_path)

