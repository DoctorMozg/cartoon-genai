from __future__ import annotations

import json
import logging
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from cartoon_genai.audio.constants import AUDIO_EXT, DIALOGUE_SUFFIX, SCENE_FILE_PATTERN
from cartoon_genai.audio.timing import SpeechTiming, load_timing
from cartoon_genai.groups.schemas.group import Group
from cartoon_genai.script.schemas.script import (
    DialogueScene,
    EffectScene,
    EstablishingScene,
)
from cartoon_genai.subtitles.box_types import BoxType
from cartoon_genai.subtitles.generator import (
    generate_effect_frames,
    generate_subtitle_frames,
)

logger = logging.getLogger(__name__)


@dataclass
class VideoInfo:
    duration: float
    fps: float
    frame_count: int


def _get_video_info(video_path: Path) -> VideoInfo:
    cmd = [
        "ffprobe",
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_streams",
        "-select_streams",
        "v:0",
        str(video_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True)  # noqa: S603
    data = json.loads(result.stdout)

    stream = data["streams"][0]
    duration = float(stream.get("duration", 0))

    fps_str = stream.get("r_frame_rate", "30/1")
    if "/" in fps_str:
        num, den = fps_str.split("/")
        fps = float(num) / float(den)
    else:
        fps = float(fps_str)

    frame_count = int(stream.get("nb_frames", int(duration * fps)))

    return VideoInfo(duration=duration, fps=fps, frame_count=frame_count)


def _is_tag_word(word: str) -> bool:
    if word.startswith("[") or word.endswith("]"):
        return True
    return not any(c.isalnum() for c in word)


def _clean_timing(timing: SpeechTiming) -> SpeechTiming:
    cleaned_words = [word for word in timing.words if not _is_tag_word(word.word)]
    return SpeechTiming(
        text=timing.text,
        words=cleaned_words,
        duration=timing.duration,
    )


def _get_character_name(character_id: str, group: Group) -> str | None:
    if character_id == "narrator":
        return None
    for char in group.characters:
        if char.id == character_id:
            return char.name
    return character_id.replace("_", " ").title()


def add_subtitles_to_clip(
    clip_path: Path,
    scene: DialogueScene | EstablishingScene,
    group: Group,
    audio_dir: Path,
    output_path: Path,
) -> Path:
    base_name = SCENE_FILE_PATTERN.format(scene.id)
    dialogue_audio = audio_dir / f"{base_name}{DIALOGUE_SUFFIX}{AUDIO_EXT}"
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

    if isinstance(scene, DialogueScene):
        character_name = _get_character_name(scene.character, group)
        box_type = BoxType(scene.box_type)
    else:
        character_name = None
        box_type = BoxType.SPEECH

    video_info = _get_video_info(clip_path)
    logger.debug(
        "Video info: %.2fs, %.1f fps, %d frames",
        video_info.duration,
        video_info.fps,
        video_info.frame_count,
    )

    with tempfile.TemporaryDirectory() as temp_dir:
        frames_dir = Path(temp_dir) / "frames"
        frame_paths = generate_subtitle_frames(
            timing=timing,
            box_type=box_type,
            output_dir=frames_dir,
            fps=video_info.fps,
            character_name=character_name,
            clip_duration=video_info.duration,
        )

        if not frame_paths:
            shutil.copy(clip_path, output_path)
            return output_path

        logger.debug("Generated %d subtitle frames", len(frame_paths))
        _overlay_frames_with_ffmpeg(clip_path, frames_dir, output_path, video_info)

    return output_path


def _overlay_frames_with_ffmpeg(
    video_path: Path,
    frames_dir: Path,
    output_path: Path,
    video_info: VideoInfo,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(video_path),
        "-framerate",
        str(video_info.fps),
        "-stream_loop",
        "-1",
        "-i",
        str(frames_dir / "subtitle_%05d.png"),
        "-filter_complex",
        "[0:v][1:v]overlay=0:0:shortest=1[out]",
        "-map",
        "[out]",
        "-map",
        "0:a?",
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-crf",
        "18",
        "-c:a",
        "copy",
        str(output_path),
    ]

    logger.info("Overlaying subtitles on %s", video_path.name)
    result = subprocess.run(cmd, check=False, capture_output=True, text=True)  # noqa: S603
    if result.returncode != 0:
        logger.error("FFmpeg error: %s", result.stderr)
        raise subprocess.CalledProcessError(result.returncode, cmd)
    logger.info("Created subtitled clip: %s", output_path.name)


def add_effect_text_to_clip(
    clip_path: Path,
    scene: EffectScene,
    output_path: Path,
) -> Path:
    if not scene.text:
        logger.debug("No effect text for scene %d, copying clip", scene.id)
        shutil.copy(clip_path, output_path)
        return output_path

    video_info = _get_video_info(clip_path)

    with tempfile.TemporaryDirectory() as temp_dir:
        frames_dir = Path(temp_dir) / "frames"
        frame_paths = generate_effect_frames(
            text=scene.text,
            output_dir=frames_dir,
            total_duration=video_info.duration,
            effect_duration=scene.duration,
            fps=video_info.fps,
        )

        if not frame_paths:
            shutil.copy(clip_path, output_path)
            return output_path

        _overlay_frames_with_ffmpeg(clip_path, frames_dir, output_path, video_info)

    logger.info("Added effect text '%s' to scene %d", scene.text, scene.id)
    return output_path
