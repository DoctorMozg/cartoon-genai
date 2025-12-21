from __future__ import annotations

import logging
from pathlib import Path

import yaml

from cartoon_genai.project.constants import SCRIPT_MANIFEST
from cartoon_genai.project.storage import get_episode_path, get_project_path
from cartoon_genai.script.schemas import Script

logger = logging.getLogger(__name__)


def save_script(
    script: Script, project_id: str, episode_num: int | None = None
) -> Path:
    if episode_num is not None:
        script_dir = get_episode_path(project_id, episode_num, script.title)
    else:
        script_dir = get_project_path(project_id)

    script_dir.mkdir(parents=True, exist_ok=True)
    yaml_path = script_dir / SCRIPT_MANIFEST

    logger.info("Saving script to: %s", yaml_path)

    content = yaml.dump(
        script.model_dump(),
        default_flow_style=False,
        allow_unicode=True,
    )
    yaml_path.write_text(content)

    logger.debug("Script saved successfully")
    return yaml_path


def load_script(project_id: str, episode_num: int | None = None) -> Script:
    project_path = get_project_path(project_id)

    if episode_num is not None:
        episode_dirs = sorted(project_path.iterdir())
        episode_dir = None
        for d in episode_dirs:
            if d.is_dir() and d.name.startswith(f"{episode_num:02d}_"):
                episode_dir = d
                break

        if episode_dir is None:
            msg = f"Episode {episode_num} not found in project {project_id}"
            raise FileNotFoundError(msg)

        yaml_path = episode_dir / SCRIPT_MANIFEST
    else:
        yaml_path = project_path / SCRIPT_MANIFEST

    logger.info("Loading script from: %s", yaml_path)

    data = yaml.safe_load(yaml_path.read_text())
    script = Script.model_validate(data)

    logger.debug("Script loaded: %s", script.title)
    return script


def script_exists(project_id: str, episode_num: int | None = None) -> bool:
    project_path = get_project_path(project_id)

    if episode_num is not None:
        episode_dirs = list(project_path.iterdir())
        for d in episode_dirs:
            if d.is_dir() and d.name.startswith(f"{episode_num:02d}_"):
                return (d / SCRIPT_MANIFEST).exists()
        return False

    return (project_path / SCRIPT_MANIFEST).exists()
