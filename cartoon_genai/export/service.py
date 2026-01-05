from __future__ import annotations

import contextlib
import logging
from pathlib import Path

from moviepy import AudioFileClip, VideoClip, VideoFileClip
from moviepy.video.fx import Loop, Resize

from cartoon_genai.animate.constants import CLIP_FILE_PATTERN, CLIPS_DIR
from cartoon_genai.audio.constants import (
    AUDIO_DIR,
    AUDIO_EXT,
    SCENE_FILE_PATTERN,
    SFX_SUFFIX,
)
from cartoon_genai.export.blending import blend_with_prev_sfx, cleanup_temp_files
from cartoon_genai.export.constants import (
    DEFAULT_AUDIO_CODEC,
    DEFAULT_BITRATE,
    DEFAULT_CODEC,
    DEFAULT_FPS,
    DEFAULT_PRESET,
    ENDING_HOLD_DURATION,
    FINAL_FILENAME,
    OUTPUT_HEIGHT,
    OUTPUT_WIDTH,
    THREADS,
)
from cartoon_genai.export.transitions import assemble_clips
from cartoon_genai.project.storage import get_episode_path, get_project_path
from cartoon_genai.script.schemas import ScriptScene, TransitionType
from cartoon_genai.script.storage import load_script
from cartoon_genai.subtitles.pipeline import SUBTITLED_DIR

logger = logging.getLogger(__name__)

DURATION_TOLERANCE = 0.05


def _upscale_to_4k(clip: VideoClip) -> VideoClip:
    if clip.w == OUTPUT_WIDTH and clip.h == OUTPUT_HEIGHT:
        return clip

    logger.debug(
        "Upscaling clip from %dx%d to %dx%d",
        clip.w,
        clip.h,
        OUTPUT_WIDTH,
        OUTPUT_HEIGHT,
    )
    return clip.with_effects([Resize(new_size=(OUTPUT_WIDTH, OUTPUT_HEIGHT))])


def _loop_extend_clip(clip: VideoClip, target_duration: float) -> VideoClip:
    if clip.duration >= target_duration:
        return clip
    return clip.with_effects([Loop(duration=target_duration)])


def _sync_clip_to_audio(clip: VideoClip, audio: AudioFileClip) -> VideoClip:
    duration_diff = abs(clip.duration - audio.duration)

    if duration_diff < DURATION_TOLERANCE:
        logger.debug(
            "Clip duration (%.3fs) close to audio (%.3fs), using as-is",
            clip.duration,
            audio.duration,
        )
        return clip.with_audio(audio)

    if clip.duration > audio.duration:
        logger.debug(
            "Trimming clip from %.2fs to %.2fs",
            clip.duration,
            audio.duration,
        )
        clip = clip.subclipped(0, audio.duration)
    else:
        logger.debug(
            "Extending clip with loop from %.2fs to %.2fs",
            clip.duration,
            audio.duration,
        )
        clip = _loop_extend_clip(clip, audio.duration)

    return clip.with_audio(audio)


def _apply_ending_hold(clip: VideoClip) -> VideoClip:
    if clip.duration >= ENDING_HOLD_DURATION:
        return clip

    logger.debug(
        "Extending last scene from %.1fs to minimum %.1fs",
        clip.duration,
        ENDING_HOLD_DURATION,
    )
    return clip.with_effects([Loop(duration=ENDING_HOLD_DURATION)])


def _get_clip_path(base_path: Path, scene_id: int) -> Path:
    subtitled_path = base_path / SUBTITLED_DIR / CLIP_FILE_PATTERN.format(scene_id)
    clips_path = base_path / CLIPS_DIR / CLIP_FILE_PATTERN.format(scene_id)
    return subtitled_path if subtitled_path.exists() else clips_path


def _get_audio_path(base_path: Path, scene_id: int) -> Path:
    return base_path / AUDIO_DIR / f"{SCENE_FILE_PATTERN.format(scene_id)}{AUDIO_EXT}"


def _get_sfx_path(base_path: Path, scene_id: int) -> Path:
    return (
        base_path
        / AUDIO_DIR
        / f"{SCENE_FILE_PATTERN.format(scene_id)}{SFX_SUFFIX}{AUDIO_EXT}"
    )


def _load_clip(base_path: Path, scene: ScriptScene) -> VideoClip:
    clip_path = _get_clip_path(base_path, scene.id)

    if not clip_path.exists():
        msg = f"Clip not found: {clip_path}"
        raise FileNotFoundError(msg)

    logger.debug("Loading clip: %s", clip_path)
    clip = VideoFileClip(str(clip_path))
    return _upscale_to_4k(clip)


def _export_video(final: VideoClip, output_path: Path) -> None:
    logger.info("Exporting to: %s", output_path)

    final.write_videofile(
        str(output_path),
        codec=DEFAULT_CODEC,
        audio_codec=DEFAULT_AUDIO_CODEC,
        fps=DEFAULT_FPS,
        preset=DEFAULT_PRESET,
        bitrate=DEFAULT_BITRATE,
        threads=THREADS,
        logger=None,
    )

    logger.info(
        "Export complete: %s (%.1f MB)",
        output_path,
        output_path.stat().st_size / 1024 / 1024,
    )


def _close_clips(
    clips_with_transitions: list[tuple[VideoClip, TransitionType]],
    audio_clips: list[AudioFileClip],
) -> None:
    for clip, _ in clips_with_transitions:
        with contextlib.suppress(OSError):
            clip.close()
    for audio in audio_clips:
        with contextlib.suppress(OSError):
            audio.close()


def export_episode(project_id: str, episode_num: int) -> Path:
    logger.info("Exporting episode %d of %s", episode_num, project_id)

    script = load_script(project_id, episode_num)
    base_path = get_episode_path(project_id, episode_num, script.title)

    clips_with_transitions: list[tuple[VideoClip, TransitionType]] = []
    audio_clips: list[AudioFileClip] = []
    temp_files: list[Path] = []
    total_scenes = len(script.scenes)

    try:
        for i, scene in enumerate(script.scenes):
            clip = _load_clip(base_path, scene)
            audio_path = _get_audio_path(base_path, scene.id)

            if not audio_path.exists():
                msg = f"Audio not found: {audio_path}"
                raise FileNotFoundError(msg)

            prev_sfx_path = None
            if i > 0:
                prev_sfx_path = _get_sfx_path(base_path, script.scenes[i - 1].id)

            audio, temp_path = blend_with_prev_sfx(audio_path, prev_sfx_path)
            audio_clips.append(audio)
            if temp_path:
                temp_files.append(temp_path)

            synced = _sync_clip_to_audio(clip, audio)

            if i == total_scenes - 1:
                synced = _apply_ending_hold(synced)

            clips_with_transitions.append((synced, scene.transition))

        logger.info("Assembling %d clips with transitions", len(clips_with_transitions))
        final = assemble_clips(clips_with_transitions)

        output_path = base_path / FINAL_FILENAME
        _export_video(final, output_path)
        final.close()

    finally:
        _close_clips(clips_with_transitions, audio_clips)
        cleanup_temp_files(temp_files)

    return output_path


def export_standalone(project_id: str) -> Path:
    logger.info("Exporting standalone project: %s", project_id)

    script = load_script(project_id)
    base_path = get_project_path(project_id)

    clips_with_transitions: list[tuple[VideoClip, TransitionType]] = []
    audio_clips: list[AudioFileClip] = []
    temp_files: list[Path] = []
    total_scenes = len(script.scenes)

    try:
        for i, scene in enumerate(script.scenes):
            clip = _load_clip(base_path, scene)
            audio_path = _get_audio_path(base_path, scene.id)

            if not audio_path.exists():
                msg = f"Audio not found: {audio_path}"
                raise FileNotFoundError(msg)

            prev_sfx_path = None
            if i > 0:
                prev_sfx_path = _get_sfx_path(base_path, script.scenes[i - 1].id)

            audio, temp_path = blend_with_prev_sfx(audio_path, prev_sfx_path)
            audio_clips.append(audio)
            if temp_path:
                temp_files.append(temp_path)

            synced = _sync_clip_to_audio(clip, audio)

            if i == total_scenes - 1:
                synced = _apply_ending_hold(synced)

            clips_with_transitions.append((synced, scene.transition))

        logger.info("Assembling %d clips with transitions", len(clips_with_transitions))
        final = assemble_clips(clips_with_transitions)

        output_path = base_path / FINAL_FILENAME
        _export_video(final, output_path)
        final.close()

    finally:
        _close_clips(clips_with_transitions, audio_clips)
        cleanup_temp_files(temp_files)

    return output_path
