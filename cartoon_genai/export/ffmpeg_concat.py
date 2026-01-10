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
    THREADS,
)

logger = logging.getLogger(__name__)


def _write_concat_file(clip_paths: list[Path], concat_path: Path) -> None:
    with concat_path.open("w") as f:
        for path in clip_paths:
            escaped = str(path).replace("'", "'\\''")
            f.write(f"file '{escaped}'\n")


def _run_ffmpeg(cmd: list[str]) -> None:
    logger.debug("Running: %s", " ".join(cmd))
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)  # noqa: S603
    if result.returncode != 0:
        logger.error("FFmpeg failed with code %d: %s", result.returncode, result.stderr)
        raise subprocess.CalledProcessError(
            result.returncode, cmd, result.stdout, result.stderr
        )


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


def get_duration(file_path: Path) -> float:
    probe_cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(file_path),
    ]
    result = subprocess.run(probe_cmd, capture_output=True, text=True, check=True)  # noqa: S603
    return float(result.stdout.strip())


def apply_fade_out(input_path: Path, output_path: Path, fade_duration: float) -> None:
    duration = get_duration(input_path)
    fade_start = max(0, duration - fade_duration)

    filter_complex = (
        f"[0:v]fade=t=out:st={fade_start}:d={fade_duration}[v];"
        f"[0:a]afade=t=out:st={fade_start}:d={fade_duration}[a]"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_path),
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


def apply_fade_in(input_path: Path, output_path: Path, fade_duration: float) -> None:
    filter_complex = (
        f"[0:v]fade=t=in:st=0:d={fade_duration}[v];"
        f"[0:a]afade=t=in:st=0:d={fade_duration}[a]"
    )

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(input_path),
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
