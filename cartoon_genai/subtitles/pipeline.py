from __future__ import annotations

import logging
from pathlib import Path

from cartoon_genai.animate.constants import CLIP_FILE_PATTERN, CLIPS_DIR
from cartoon_genai.audio.constants import AUDIO_DIR
from cartoon_genai.groups.schemas.group import Group
from cartoon_genai.groups.storage import load_group
from cartoon_genai.project import load_project
from cartoon_genai.project.storage import get_episode_path, get_project_path
from cartoon_genai.script.schemas import ScriptScene
from cartoon_genai.script.storage import load_script
from cartoon_genai.subtitles.service import add_subtitles_to_clip

logger = logging.getLogger(__name__)

SUBTITLED_DIR = "subtitled"


def _process_scene_subtitles(
    base_path: Path,
    scene: ScriptScene,
    group: Group,
) -> None:
    clips_dir = base_path / CLIPS_DIR
    subtitled_dir = base_path / SUBTITLED_DIR
    audio_dir = base_path / AUDIO_DIR

    subtitled_dir.mkdir(parents=True, exist_ok=True)

    clip_name = CLIP_FILE_PATTERN.format(scene.id)
    clip_path = clips_dir / clip_name
    output_path = subtitled_dir / clip_name

    if not clip_path.exists():
        logger.warning("Clip not found for scene %d: %s", scene.id, clip_path)
        return

    logger.info("Adding subtitles to scene %d", scene.id)
    add_subtitles_to_clip(
        clip_path=clip_path,
        scene=scene,
        group=group,
        audio_dir=audio_dir,
        output_path=output_path,
    )


def generate_episode_subtitles(project_id: str, episode_num: int) -> None:
    logger.info("Generating subtitles for episode %d of %s", episode_num, project_id)

    project = load_project(project_id)
    group = load_group(project.group)
    script = load_script(project_id, episode_num)
    base_path = get_episode_path(project_id, episode_num, script.title)

    for scene in script.scenes:
        _process_scene_subtitles(base_path, scene, group)

    logger.info("Subtitles complete for %d scenes", len(script.scenes))


def generate_standalone_subtitles(project_id: str) -> None:
    logger.info("Generating subtitles for standalone project: %s", project_id)

    project = load_project(project_id)
    group = load_group(project.group)
    script = load_script(project_id)
    base_path = get_project_path(project_id)

    for scene in script.scenes:
        _process_scene_subtitles(base_path, scene, group)

    logger.info("Subtitles complete for %d scenes", len(script.scenes))

