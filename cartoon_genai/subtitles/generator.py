from __future__ import annotations

import math
from pathlib import Path

from PIL import Image

from cartoon_genai.audio.timing import SpeechTiming
from cartoon_genai.subtitles.box_types import BoxType
from cartoon_genai.subtitles.constants import (
    FADE_IN_DURATION,
    FADE_OUT_DURATION,
    HOLD_AFTER_SPEECH,
)
from cartoon_genai.subtitles.renderer import render_caption_frame
from cartoon_genai.groups.schemas.group import SubtitleStyle


def _get_box_opacity(
    t: float, speech_end: float, total_duration: float
) -> float:
    fade_out_start = speech_end + HOLD_AFTER_SPEECH

    if t < FADE_IN_DURATION:
        return t / FADE_IN_DURATION
    elif t < fade_out_start:
        return 1.0
    elif t < fade_out_start + FADE_OUT_DURATION:
        progress = (t - fade_out_start) / FADE_OUT_DURATION
        return 1.0 - progress
    else:
        return 0.0


def _get_visible_words_at_time(timing: SpeechTiming, t: float) -> int:
    count = 0
    for word_timing in timing.words:
        if t >= word_timing.start:
            count += 1
    return count


def generate_subtitle_frames(
    timing: SpeechTiming,
    box_type: BoxType,
    style: SubtitleStyle,
    output_dir: Path,
    fps: float = 30.0,
    character_name: str | None = None,
) -> list[Path]:
    words = [w.word for w in timing.words]
    speech_end = timing.words[-1].end if timing.words else 0.0
    total_duration = speech_end + HOLD_AFTER_SPEECH + FADE_OUT_DURATION
    total_frames = int(math.ceil(total_duration * fps))

    output_dir.mkdir(parents=True, exist_ok=True)
    frame_paths: list[Path] = []

    for frame_idx in range(total_frames):
        t = frame_idx / fps
        box_opacity = _get_box_opacity(t, speech_end, total_duration)

        if box_opacity <= 0.01:
            continue

        visible_words = _get_visible_words_at_time(timing, t)

        frame = render_caption_frame(
            words=words,
            visible_words=visible_words,
            box_type=box_type,
            style=style,
            character_name=character_name,
            box_opacity=box_opacity,
        )

        frame_path = output_dir / f"subtitle_{frame_idx:05d}.png"
        frame.save(frame_path, "PNG")
        frame_paths.append(frame_path)

    return frame_paths

