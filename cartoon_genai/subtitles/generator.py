from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path

from cartoon_genai.audio.timing import SpeechTiming
from cartoon_genai.subtitles.box_types import BoxType
from cartoon_genai.subtitles.constants import (
    FADE_IN_DURATION,
    FADE_OUT_DURATION,
    HOLD_AFTER_SPEECH,
    MAX_VISIBLE_WORDS,
    WORD_FADE_DURATION,
)
from cartoon_genai.subtitles.renderer import (
    get_box_layout,
    render_caption_frame,
    render_effect_frame,
)

BRACKET_TAG_PATTERN = re.compile(r"^\[.*\]$")
TRANSITION_DURATION = 0.20


@dataclass(frozen=True)
class LayoutTarget:
    time: float
    w: int
    h: int


def _get_box_opacity(t: float, speech_end: float, total_duration: float) -> float:
    fade_out_start = min(
        speech_end + HOLD_AFTER_SPEECH, total_duration - FADE_OUT_DURATION
    )

    if t < FADE_IN_DURATION:
        return t / FADE_IN_DURATION
    if t < fade_out_start:
        return 1.0
    if t < fade_out_start + FADE_OUT_DURATION:
        progress = (t - fade_out_start) / FADE_OUT_DURATION
        return 1.0 - progress
    return 0.0


def _is_bracket_tag(word: str) -> bool:
    if BRACKET_TAG_PATTERN.match(word):
        return True
    return not any(c.isalnum() for c in word)


def _get_current_window(
    word_timings: list[tuple[str, float]], t: float
) -> tuple[int, int]:
    if not word_timings:
        return 0, 0

    current_word_idx = 0
    for i, (_, start_time) in enumerate(word_timings):
        if t >= start_time:
            current_word_idx = i

    window_start = (current_word_idx // MAX_VISIBLE_WORDS) * MAX_VISIBLE_WORDS
    window_end = min(window_start + MAX_VISIBLE_WORDS, len(word_timings))
    return window_start, window_end


def _get_word_opacities_windowed(
    word_timings: list[tuple[str, float]], t: float, window_start: int, window_end: int
) -> list[float]:
    opacities = []
    for i in range(window_start, window_end):
        _, start_time = word_timings[i]
        if t < start_time:
            opacities.append(0.0)
        elif t < start_time + WORD_FADE_DURATION:
            progress = (t - start_time) / WORD_FADE_DURATION
            opacities.append(progress)
        else:
            opacities.append(1.0)
    return opacities


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * max(0.0, min(1.0, t))


def _build_layout_targets(
    filtered: list[tuple[str, float]],
    character_name: str | None,
) -> list[LayoutTarget]:
    targets: list[LayoutTarget] = []
    for window_start_idx in range(0, len(filtered), MAX_VISIBLE_WORDS):
        window_end_idx = min(window_start_idx + MAX_VISIBLE_WORDS, len(filtered))
        start_time = filtered[window_start_idx][1] if window_start_idx > 0 else 0.0
        window_words = [w for w, _ in filtered[window_start_idx:window_end_idx]]
        w, h = get_box_layout(window_words, character_name)
        targets.append(LayoutTarget(time=start_time, w=w, h=h))
    return sorted(targets, key=lambda t: t.time)


def _current_target_index(t: float, targets: list[LayoutTarget]) -> int:
    idx = 0
    for i, target in enumerate(targets):
        if t >= target.time:
            idx = i
        else:
            break
    return idx


def _interpolated_size(t: float, targets: list[LayoutTarget]) -> tuple[int, int]:
    if not targets:
        return 0, 0

    idx = _current_target_index(t, targets)
    curr = targets[idx]

    if idx == 0:
        return curr.w, curr.h

    switch_time = curr.time
    half_dur = TRANSITION_DURATION / 2

    if abs(t - switch_time) >= half_dur:
        return curr.w, curr.h

    prev = targets[idx - 1]
    progress = (t - (switch_time - half_dur)) / TRANSITION_DURATION

    interp_w = _lerp(prev.w, curr.w, progress)
    interp_h = _lerp(prev.h, curr.h, progress)

    if t < switch_time:
        interp_w = max(interp_w, prev.w)
        interp_h = max(interp_h, prev.h)
    else:
        interp_w = max(interp_w, curr.w)
        interp_h = max(interp_h, curr.h)

    return int(interp_w), int(interp_h)


def generate_subtitle_frames(  # noqa: PLR0913
    timing: SpeechTiming,
    box_type: BoxType,
    output_dir: Path,
    fps: float = 30.0,
    character_name: str | None = None,
    clip_duration: float | None = None,
) -> list[Path]:
    filtered = [(w.word, w.start) for w in timing.words if not _is_bracket_tag(w.word)]
    if not filtered:
        return []

    speech_end = timing.words[-1].end if timing.words else 0.0
    total_duration = clip_duration if clip_duration else timing.duration
    total_frames = math.ceil(total_duration * fps)

    output_dir.mkdir(parents=True, exist_ok=True)
    frame_paths: list[Path] = []

    layout_targets = _build_layout_targets(filtered, character_name)

    for frame_idx in range(total_frames):
        t = frame_idx / fps
        box_opacity = _get_box_opacity(t, speech_end, total_duration)

        window_start, window_end = _get_current_window(filtered, t)
        window_words = [w for w, _ in filtered[window_start:window_end]]
        word_opacities = _get_word_opacities_windowed(
            filtered, t, window_start, window_end
        )

        target_w, target_h = _interpolated_size(t, layout_targets)

        frame = render_caption_frame(
            words=window_words,
            word_opacities=word_opacities,
            box_type=box_type,
            character_name=character_name,
            box_opacity=max(0.0, box_opacity),
            override_width=target_w,
            override_height=target_h,
        )

        frame_path = output_dir / f"subtitle_{frame_idx:05d}.png"
        frame.save(frame_path, "PNG")
        frame_paths.append(frame_path)

    return frame_paths


def generate_effect_frames(
    text: str,
    output_dir: Path,
    total_duration: float,
    effect_duration: float,
    fps: float = 30.0,
) -> list[Path]:
    total_frames = math.ceil(total_duration * fps)
    output_dir.mkdir(parents=True, exist_ok=True)
    frame_paths: list[Path] = []

    for frame_idx in range(total_frames):
        t = frame_idx / fps
        # Use effect_duration as the "speech end" time
        opacity = _get_box_opacity(t, effect_duration, total_duration)

        frame = render_effect_frame(
            text=text,
            opacity=max(0.0, opacity),
        )

        frame_path = output_dir / f"subtitle_{frame_idx:05d}.png"
        frame.save(frame_path, "PNG")
        frame_paths.append(frame_path)

    return frame_paths
