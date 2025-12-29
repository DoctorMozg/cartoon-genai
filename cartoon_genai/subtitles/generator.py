from __future__ import annotations

import math
import re
from pathlib import Path

from cartoon_genai.audio.timing import SpeechTiming
from cartoon_genai.groups.schemas.group import SubtitleStyle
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
    return bool(BRACKET_TAG_PATTERN.match(word))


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


def generate_subtitle_frames(  # noqa: PLR0913
    timing: SpeechTiming,
    box_type: BoxType,
    style: SubtitleStyle,
    output_dir: Path,
    fps: float = 30.0,
    character_name: str | None = None,
    clip_duration: float | None = None,
) -> list[Path]:
    filtered = [(w.word, w.start) for w in timing.words if not _is_bracket_tag(w.word)]

    speech_end = timing.words[-1].end if timing.words else 0.0
    total_duration = clip_duration if clip_duration else timing.duration
    total_frames = math.ceil(total_duration * fps)

    output_dir.mkdir(parents=True, exist_ok=True)
    frame_paths: list[Path] = []

    # 1. Pre-calculate layout targets for each window segment
    layout_targets = []  # List of (start_time, width, height)
    
    # Identify all window switch times
    # A window switches when current_word_idx crosses a multiple of MAX_VISIBLE_WORDS
    # We can just iterate through all potential window starts
    num_words = len(filtered)
    if num_words > 0:
        for i in range(0, num_words, MAX_VISIBLE_WORDS):
            window_start_idx = i
            window_end_idx = min(i + MAX_VISIBLE_WORDS, num_words)
            
            # The window starts when the first word in the window starts
            # For the first window (i=0), start time is effectively 0 (or very early)
            # For subsequent windows, it's the start time of the first word in that window
            start_time = filtered[window_start_idx][1] if i > 0 else 0.0
            
            words_in_window = [w for w, _ in filtered[window_start_idx:window_end_idx]]
            w, h = get_box_layout(words_in_window, character_name)
            layout_targets.append({"time": start_time, "w": w, "h": h})

    # Sort targets by time just in case
    layout_targets.sort(key=lambda x: x["time"])

    for frame_idx in range(total_frames):
        t = frame_idx / fps
        box_opacity = _get_box_opacity(t, speech_end, total_duration)

        window_start, window_end = _get_current_window(filtered, t)
        window_words = [w for w, _ in filtered[window_start:window_end]]
        word_opacities = _get_word_opacities_windowed(
            filtered, t, window_start, window_end
        )

        # 2. Interpolate Box Dimensions
        target_w, target_h = 0, 0
        
        # Find current segment
        current_target_idx = 0
        for i, target in enumerate(layout_targets):
            if t >= target["time"]:
                current_target_idx = i
            else:
                break
        
        if not layout_targets:
             # Fallback if no words
             # This happens if filtered is empty
             pass
        else:
            curr = layout_targets[current_target_idx]
            target_w, target_h = curr["w"], curr["h"]

            # Check if we should be transitioning TO this target FROM the previous one
            # Transition happens AROUND curr["time"].
            # If t is close to curr["time"] (and it's not the very first window), interpolate
            if current_target_idx > 0:
                switch_time = curr["time"]
                # Transition window: [switch_time - half_dur, switch_time + half_dur]
                half_dur = TRANSITION_DURATION / 2
                
                if abs(t - switch_time) < half_dur:
                    prev = layout_targets[current_target_idx - 1]
                    progress = (t - (switch_time - half_dur)) / TRANSITION_DURATION
                    
                    interp_w = _lerp(prev["w"], curr["w"], progress)
                    interp_h = _lerp(prev["h"], curr["h"], progress)
                    
                    # To avoid clipping text during transition:
                    # If growing: ensure we are at least 'prev' size until close to switch? 
                    # Actually, simple Lerp is usually fine for subtitle box resizing 
                    # as long as padding is sufficient.
                    # But strictly:
                    # If prev_w > curr_w (Shrinking): We display PREV text until switch_time.
                    #   So box must accommodate PREV width until switch_time.
                    #   So we shouldn't shrink below prev_w until t > switch_time.
                    # If prev_w < curr_w (Growing): We display PREV text until switch_time.
                    #   Growing early is safe.
                    
                    if t < switch_time:
                         # Still showing previous text
                         # Safety constraint: dimension shouldn't be smaller than prev dimension
                         interp_w = max(interp_w, prev["w"])
                         interp_h = max(interp_h, prev["h"])
                    else:
                         # Showing new text
                         # Safety constraint: dimension shouldn't be smaller than curr dimension
                         interp_w = max(interp_w, curr["w"])
                         interp_h = max(interp_h, curr["h"])
                    
                    target_w, target_h = int(interp_w), int(interp_h)

        frame = render_caption_frame(
            words=window_words,
            word_opacities=word_opacities,
            box_type=box_type,
            style=style,
            character_name=character_name,
            box_opacity=max(0.0, box_opacity),
            override_width=target_w if layout_targets else None,
            override_height=target_h if layout_targets else None,
        )

        frame_path = output_dir / f"subtitle_{frame_idx:05d}.png"
        frame.save(frame_path, "PNG")
        frame_paths.append(frame_path)

    return frame_paths


def generate_effect_frames(
    text: str,
    style: SubtitleStyle,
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
            style=style,
            opacity=max(0.0, opacity),
        )

        frame_path = output_dir / f"subtitle_{frame_idx:05d}.png"
        frame.save(frame_path, "PNG")
        frame_paths.append(frame_path)

    return frame_paths
