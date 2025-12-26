from __future__ import annotations

import logging
from pathlib import Path

from cartoon_genai.audio.service import (
    _apply_ambient_and_music_to_scenes,
    _calculate_total_duration,
    generate_all_ambient,
)
from cartoon_genai.groups import load_group
from cartoon_genai.music.constants import MUSIC_FILENAME
from cartoon_genai.music.generator import generate_music, unload_model
from cartoon_genai.project import load_project
from cartoon_genai.project.storage import get_episode_path, get_project_path
from cartoon_genai.script.storage import load_script

logger = logging.getLogger(__name__)


def _get_audio_dir(project_id: str, episode_num: int | None) -> Path:
    if episode_num is not None:
        script = load_script(project_id, episode_num)
        base = get_episode_path(project_id, episode_num, script.title)
    else:
        base = get_project_path(project_id)

    audio_dir = base / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    return audio_dir


def generate_music_file(
    prompt: str,
    duration_seconds: float,
    output_path: Path,
) -> Path:
    logger.info("Generating music to: %s", output_path)

    try:
        audio = generate_music(prompt, duration_seconds)
        audio.export(str(output_path), format="wav")
        logger.info("Saved music: %s (%d ms)", output_path, len(audio))
        return output_path
    finally:
        unload_model()


def generate_episode_music(
    project_id: str,
    episode_num: int,
    duration_seconds: float | None = None,
) -> Path:
    project = load_project(project_id)
    group = load_group(project.group)
    script = load_script(project_id, episode_num)

    if not group.music_prompt:
        msg = f"Group {project.group} has no music_prompt configured"
        raise ValueError(msg)

    audio_dir = _get_audio_dir(project_id, episode_num)
    music_path = audio_dir / MUSIC_FILENAME

    duration = duration_seconds or _calculate_total_duration(script.scenes, audio_dir)
    generate_music_file(group.music_prompt, duration, music_path)

    logger.info("Generating ambient sounds for locations")
    ambient_paths = generate_all_ambient(script.scenes, group, audio_dir, project)

    logger.info("Applying ambient and music to scenes")
    _apply_ambient_and_music_to_scenes(
        script.scenes, audio_dir, ambient_paths, music_path, project
    )

    return music_path


def generate_standalone_music(
    project_id: str,
    duration_seconds: float | None = None,
) -> Path:
    project = load_project(project_id)
    group = load_group(project.group)
    script = load_script(project_id)

    if not group.music_prompt:
        msg = f"Group {project.group} has no music_prompt configured"
        raise ValueError(msg)

    audio_dir = _get_audio_dir(project_id, None)
    music_path = audio_dir / MUSIC_FILENAME

    duration = duration_seconds or _calculate_total_duration(script.scenes, audio_dir)
    generate_music_file(group.music_prompt, duration, music_path)

    logger.info("Generating ambient sounds for locations")
    ambient_paths = generate_all_ambient(script.scenes, group, audio_dir, project)

    logger.info("Applying ambient and music to scenes")
    _apply_ambient_and_music_to_scenes(
        script.scenes, audio_dir, ambient_paths, music_path, project
    )

    return music_path


def preview_music(
    prompt: str,
    output_path: Path,
    duration_seconds: float = 22.0,
) -> Path:
    logger.info("Previewing music: %s", prompt[:50])
    return generate_music_file(prompt, duration_seconds, output_path)
