from __future__ import annotations

import logging
from pathlib import Path

import yaml

from cartoon_genai.cameraman.constants import VISUALS_FILE
from cartoon_genai.cameraman.schemas import EpisodeVisuals, SceneVisuals
from cartoon_genai.project.storage import get_episode_path, get_project_path

logger = logging.getLogger(__name__)


def _get_visuals_path(project_id: str, episode_num: int | None, title: str) -> Path:
    if episode_num is not None:
        base = get_episode_path(project_id, episode_num, title)
    else:
        base = get_project_path(project_id)
    return base / VISUALS_FILE


def save_visuals(
    visuals: EpisodeVisuals,
    project_id: str,
    episode_num: int | None,
    title: str,
) -> Path:
    path = _get_visuals_path(project_id, episode_num, title)
    path.parent.mkdir(parents=True, exist_ok=True)

    data = visuals.model_dump(exclude_none=True)
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False))

    logger.info("Saved visuals: %s", path)
    return path


def load_visuals(
    project_id: str,
    episode_num: int | None = None,
    title: str = "",
) -> EpisodeVisuals | None:
    path = _get_visuals_path(project_id, episode_num, title)

    if not path.exists():
        logger.debug("Visuals file not found: %s", path)
        return None

    data = yaml.safe_load(path.read_text())
    return EpisodeVisuals.model_validate(data)


def get_scene_audio_prompt(
    project_id: str,
    scene_id: int,
    episode_num: int | None = None,
    title: str = "",
) -> str:
    visuals = load_visuals(project_id, episode_num, title)
    if visuals:
        for scene in visuals.scenes:
            if scene.scene_id == scene_id:
                return scene.audio_prompt
    return "Subtle ambient sounds"


def save_scene_visuals(
    visuals: SceneVisuals,
    project_id: str,
    episode_num: int | None,
    title: str,
) -> None:
    existing = load_visuals(project_id, episode_num, title)
    if existing is None:
        existing = EpisodeVisuals(episode_number=episode_num, scenes=[])

    existing.scenes = [s for s in existing.scenes if s.scene_id != visuals.scene_id]
    existing.scenes.append(visuals)
    existing.scenes.sort(key=lambda s: s.scene_id)

    save_visuals(existing, project_id, episode_num, title)
