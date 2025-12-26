from __future__ import annotations

import logging
import shutil
import subprocess
import tempfile
from pathlib import Path

from moviepy import VideoFileClip

from cartoon_genai.audio.timing import SpeechTiming, WordTiming, load_timing
from cartoon_genai.groups.schemas.group import Group, SubtitleStyle
from cartoon_genai.script.schemas.script import DialogueScene, EffectScene
from cartoon_genai.subtitles.box_types import BoxType
from cartoon_genai.subtitles.generator import generate_subtitle_frames
from cartoon_genai.subtitles.schemas import (
    EFFECT_SUBTITLE_STYLE,
    NARRATOR_SUBTITLE_STYLE,
)

logger = logging.getLogger(__name__)

DEFAULT_FPS = 30.0


def _is_tag_word(word: str) -> bool:
    return word.startswith("[") or word.endswith("]")


def _clean_timing(timing: SpeechTiming) -> SpeechTiming:
    cleaned_words = [word for word in timing.words if not _is_tag_word(word.word)]
    return SpeechTiming(
        text=timing.text,
        words=cleaned_words,
        duration=timing.duration,
    )


def _get_character_style(
    character_id: str, group: Group
) -> tuple[SubtitleStyle, str | None]:
    if character_id == "narrator":
        return NARRATOR_SUBTITLE_STYLE, None

    for char in group.characters:
        if char.id == character_id:
            return char.subtitle_style, char.name

    return group.guest_subtitle_style, character_id.replace("_", " ").title()


def add_subtitles_to_clip(  # noqa: PLR0913
    clip_path: Path,
    scene: DialogueScene,
    group: Group,
    audio_dir: Path,
    output_path: Path,
    fps: float = DEFAULT_FPS,
) -> Path:
    dialogue_audio = audio_dir / f"scene_{scene.id:03d}_dialogue.mp3"
    timing = load_timing(dialogue_audio)

    if not timing or not timing.words:
        logger.warning(
            "No timing data for scene %d, copying clip without subtitles", scene.id
        )
        shutil.copy(clip_path, output_path)
        return output_path

    timing = _clean_timing(timing)

    if not timing.words:
        logger.warning(
            "No words left after cleaning tags for scene %d, skipping subtitles",
            scene.id,
        )
        shutil.copy(clip_path, output_path)
        return output_path

    style, character_name = _get_character_style(scene.character, group)
    box_type = BoxType(scene.box_type)

    clip = VideoFileClip(str(clip_path))
    clip_duration = clip.duration
    clip.close()

    with tempfile.TemporaryDirectory() as temp_dir:
        frames_dir = Path(temp_dir) / "frames"
        frame_paths = generate_subtitle_frames(
            timing=timing,
            box_type=box_type,
            style=style,
            output_dir=frames_dir,
            fps=fps,
            character_name=character_name,
            clip_duration=clip_duration,
        )

        if not frame_paths:
            shutil.copy(clip_path, output_path)
            return output_path

        _overlay_frames_with_ffmpeg(clip_path, frames_dir, output_path, fps)

    return output_path


def _overlay_frames_with_ffmpeg(
    video_path: Path,
    frames_dir: Path,
    output_path: Path,
    fps: float,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-framerate",
        str(fps),
        "-i",
        str(frames_dir / "subtitle_%05d.png"),
        "-filter_complex",
        "[0:v][1:v]overlay=0:0[out]",
        "-map",
        "[out]",
        "-map",
        "0:a?",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "18",
        "-c:a",
        "copy",
        str(output_path),
    ]

    logger.info("Overlaying subtitles on %s", video_path.name)
    subprocess.run(cmd, check=True, capture_output=True)  # noqa: S603
    logger.info("Created subtitled clip: %s", output_path.name)


def add_effect_text_to_clip(
    clip_path: Path,
    scene: EffectScene,
    output_path: Path,
    fps: float = DEFAULT_FPS,
) -> Path:
    if not scene.text:
        logger.debug("No effect text for scene %d, copying clip", scene.id)
        shutil.copy(clip_path, output_path)
        return output_path

    clip = VideoFileClip(str(clip_path))
    clip_duration = clip.duration
    clip.close()

    timing = SpeechTiming(
        text=scene.text,
        words=[WordTiming(word=scene.text, start=0.0, end=clip_duration)],
        duration=clip_duration,
    )

    box_type = BoxType.EFFECT

    with tempfile.TemporaryDirectory() as temp_dir:
        frames_dir = Path(temp_dir) / "frames"
        frame_paths = generate_subtitle_frames(
            timing=timing,
            box_type=box_type,
            style=EFFECT_SUBTITLE_STYLE,
            output_dir=frames_dir,
            fps=fps,
            character_name=None,
            clip_duration=clip_duration,
        )

        if not frame_paths:
            shutil.copy(clip_path, output_path)
            return output_path

        _overlay_frames_with_ffmpeg(clip_path, frames_dir, output_path, fps)

    logger.info("Added effect text '%s' to scene %d", scene.text, scene.id)
    return output_path
