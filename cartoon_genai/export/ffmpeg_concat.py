from __future__ import annotations

import logging
import subprocess
import tempfile
from pathlib import Path

from cartoon_genai.export.constants import (
    DEFAULT_AUDIO_CODEC,
    DEFAULT_BITRATE,
    DEFAULT_CODEC,
    DEFAULT_FPS,
    DEFAULT_PRESET,
    FADE_DURATION,
    THREADS,
    TRANSITION_DURATION,
)
from cartoon_genai.script.schemas import TransitionType

logger = logging.getLogger(__name__)


def _write_concat_file(clip_paths: list[Path], concat_path: Path) -> None:
    with concat_path.open("w") as f:
        for path in clip_paths:
            escaped = str(path).replace("'", "'\\''")
            f.write(f"file '{escaped}'\n")


def _run_ffmpeg(cmd: list[str]) -> None:
    logger.debug("Running: %s", " ".join(cmd))
    subprocess.run(cmd, check=True, capture_output=True)  # noqa: S603


def concat_with_cuts(clip_paths: list[Path], output_path: Path) -> None:
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False) as f:
        concat_file = Path(f.name)

    try:
        _write_concat_file(clip_paths, concat_file)

        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
            "-c:v",
            "copy",
            "-c:a",
            "copy",
            str(output_path),
        ]
        _run_ffmpeg(cmd)
    finally:
        concat_file.unlink(missing_ok=True)


def concat_two_with_xfade(
    clip1_path: Path,
    clip2_path: Path,
    output_path: Path,
    transition: TransitionType,
) -> None:
    duration = TRANSITION_DURATION if transition == "dissolve" else FADE_DURATION

    probe_cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(clip1_path),
    ]
    result = subprocess.run(probe_cmd, capture_output=True, text=True, check=True)  # noqa: S603
    clip1_duration = float(result.stdout.strip())
    offset = max(0, clip1_duration - duration)

    xfade_type = "fade" if transition == "fade" else "fade"

    filter_complex = (
        f"[0:v][1:v]xfade=transition={xfade_type}:duration={duration}:offset={offset}[v];"
        f"[0:a][1:a]acrossfade=d={duration}[a]"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(clip1_path),
        "-i",
        str(clip2_path),
        "-filter_complex",
        filter_complex,
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-c:v",
        DEFAULT_CODEC,
        "-preset",
        DEFAULT_PRESET,
        "-b:v",
        DEFAULT_BITRATE,
        "-c:a",
        DEFAULT_AUDIO_CODEC,
        "-threads",
        str(THREADS),
        "-r",
        str(DEFAULT_FPS),
        str(output_path),
    ]
    _run_ffmpeg(cmd)
