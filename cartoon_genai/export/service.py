from __future__ import annotations

import logging
import shutil
import tempfile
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
    DEFAULT_AUDIO_BITRATE,
    DEFAULT_AUDIO_CODEC,
    DEFAULT_BITRATE,
    DEFAULT_CODEC,
    DEFAULT_FPS,
    DEFAULT_PRESET,
    ENDING_HOLD_DURATION,
    OUTPUT_HEIGHT,
    OUTPUT_WIDTH,
    THREADS,
    TRANSITION_DURATION,
)
from cartoon_genai.export.ffmpeg_concat import (
    apply_fade_in,
    apply_fade_out,
    concat_with_cuts,
)
from cartoon_genai.project.storage import (
    get_episode_path,
    get_project_path,
    load_project,
)
from cartoon_genai.script.schemas import Script, ScriptScene, TransitionType
from cartoon_genai.script.storage import load_script
from cartoon_genai.subtitles.pipeline import SUBTITLED_DIR

logger = logging.getLogger(__name__)

DURATION_TOLERANCE = 0.05


def _generate_output_filename(project_name: str, script: Script) -> str:
    if script.mode == "standalone":
        return f"{project_name}.mp4"
    return f"{project_name} - Episode {script.episode_number:02d}: {script.title}.mp4"


def _upscale_to_4k(clip: VideoClip) -> VideoClip:
    if clip.w == OUTPUT_WIDTH and clip.h == OUTPUT_HEIGHT:
        return clip
    return clip.with_effects([Resize(new_size=(OUTPUT_WIDTH, OUTPUT_HEIGHT))])


def _loop_extend_clip(clip: VideoClip, target_duration: float) -> VideoClip:
    if clip.duration >= target_duration:
        return clip
    return clip.with_effects([Loop(duration=target_duration)])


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


def _sync_and_write_clip(
    clip: VideoClip,
    audio: AudioFileClip,
    output_path: Path,
    is_last: bool,
) -> None:
    original_clip_duration = clip.duration

    if is_last:
        target_duration = max(
            audio.duration, original_clip_duration, ENDING_HOLD_DURATION
        )
        clip = _loop_extend_clip(clip, target_duration)
        clip = clip.with_audio(audio)
    else:
        duration_diff = abs(clip.duration - audio.duration)
        if duration_diff >= DURATION_TOLERANCE:
            if clip.duration > audio.duration:
                clip = clip.subclipped(0, audio.duration)
            else:
                clip = _loop_extend_clip(clip, audio.duration)
        clip = clip.with_audio(audio)

    clip.write_videofile(
        str(output_path),
        codec=DEFAULT_CODEC,
        audio_codec=DEFAULT_AUDIO_CODEC,
        audio_bitrate=DEFAULT_AUDIO_BITRATE,
        fps=DEFAULT_FPS,
        preset=DEFAULT_PRESET,
        bitrate=DEFAULT_BITRATE,
        threads=THREADS,
        logger=None,
    )
    clip.close()
    audio.close()


def _prepare_scene(
    base_path: Path,
    scene: ScriptScene,
    prev_scene: ScriptScene | None,
    output_path: Path,
    is_last: bool,
) -> Path | None:
    clip_path = _get_clip_path(base_path, scene.id)
    audio_path = _get_audio_path(base_path, scene.id)

    if not clip_path.exists():
        msg = f"Clip not found: {clip_path}"
        raise FileNotFoundError(msg)

    if not audio_path.exists():
        msg = f"Audio not found: {audio_path}"
        raise FileNotFoundError(msg)

    prev_sfx_path = None
    if prev_scene:
        prev_sfx_path = _get_sfx_path(base_path, prev_scene.id)

    audio, temp_audio_path = blend_with_prev_sfx(audio_path, prev_sfx_path)

    clip = VideoFileClip(str(clip_path))
    clip = _upscale_to_4k(clip)
    _sync_and_write_clip(clip, audio, output_path, is_last)

    return temp_audio_path


def _apply_transition_fades(
    prepared_clips: list[tuple[Path, TransitionType]],
    temp_dir: Path,
) -> list[Path]:
    final_clips: list[Path] = []

    for i, (clip_path, transition) in enumerate(prepared_clips):
        prev_transition = prepared_clips[i - 1][1] if i > 0 else "cut"
        needs_fade_in = prev_transition == "dissolve"
        needs_fade_out = transition == "dissolve"

        if not needs_fade_in and not needs_fade_out:
            final_clips.append(clip_path)
            continue

        current = clip_path
        if needs_fade_in:
            fade_in_path = temp_dir / f"fadein_{i:03d}.mp4"
            apply_fade_in(current, fade_in_path, TRANSITION_DURATION)
            current = fade_in_path

        if needs_fade_out:
            fade_out_path = temp_dir / f"fadeout_{i:03d}.mp4"
            apply_fade_out(current, fade_out_path, TRANSITION_DURATION)
            current = fade_out_path

        final_clips.append(current)

    return final_clips


def _assemble_with_ffmpeg(
    prepared_clips: list[tuple[Path, TransitionType]],
    output_path: Path,
    temp_dir: Path,
) -> None:
    if len(prepared_clips) == 1:
        shutil.copy(prepared_clips[0][0], output_path)
        return

    final_clips = _apply_transition_fades(prepared_clips, temp_dir)
    concat_with_cuts(final_clips, output_path)


def _export_episode_impl(
    script: Script,
    base_path: Path,
    output_filename: str,
) -> Path:
    temp_files: list[Path] = []
    total_scenes = len(script.scenes)

    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        prepared_clips: list[tuple[Path, TransitionType]] = []

        for i, scene in enumerate(script.scenes):
            logger.info("Preparing scene %d/%d", i + 1, total_scenes)

            prev_scene = script.scenes[i - 1] if i > 0 else None
            prepared_path = temp_path / f"prepared_{scene.id:03d}.mp4"
            is_last = i == total_scenes - 1

            temp_audio = _prepare_scene(
                base_path, scene, prev_scene, prepared_path, is_last
            )
            if temp_audio:
                temp_files.append(temp_audio)

            prepared_clips.append((prepared_path, scene.transition))

        logger.info("Assembling %d clips with FFmpeg", len(prepared_clips))
        output_path = base_path / output_filename
        _assemble_with_ffmpeg(prepared_clips, output_path, temp_path)

        cleanup_temp_files(temp_files)

    logger.info(
        "Export complete: %s (%.1f MB)",
        output_path,
        output_path.stat().st_size / 1024 / 1024,
    )
    return output_path


def export_episode(project_id: str, episode_num: int) -> Path:
    logger.info("Exporting episode %d of %s", episode_num, project_id)
    project = load_project(project_id)
    script = load_script(project_id, episode_num)
    base_path = get_episode_path(project_id, episode_num, script.title)
    output_filename = _generate_output_filename(project.name, script)
    return _export_episode_impl(script, base_path, output_filename)


def export_standalone(project_id: str) -> Path:
    logger.info("Exporting standalone project: %s", project_id)
    project = load_project(project_id)
    script = load_script(project_id)
    base_path = get_project_path(project_id)
    output_filename = _generate_output_filename(project.name, script)
    return _export_episode_impl(script, base_path, output_filename)
