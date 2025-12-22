from __future__ import annotations

import logging
import re
from pathlib import Path

import yaml

from cartoon_genai.project.constants import (
    FINAL_DIR,
    PROJECT_MANIFEST,
    PROMPT_FILE,
    SERIES_MANIFEST,
    STORY_BIBLE_MANIFEST,
)
from cartoon_genai.project.schemas import Project, SeriesPlan, StoryBible
from cartoon_genai.settings import settings

logger = logging.getLogger(__name__)


def get_output_path() -> Path:
    return Path(settings.output_path)


def get_project_path(project_id: str) -> Path:
    return get_output_path() / project_id


def slugify(title: str) -> str:
    slug = title.lower()
    slug = re.sub(r"[^a-z0-9\s-]", "", slug)
    slug = re.sub(r"[\s-]+", "_", slug)
    return slug.strip("_")


def get_episode_folder_name(number: int, title: str) -> str:
    return f"{number:02d}_{slugify(title)}"


def get_episode_path(project_id: str, number: int, title: str) -> Path:
    folder_name = get_episode_folder_name(number, title)
    return get_project_path(project_id) / folder_name


def save_project(project: Project, project_id: str) -> Path:
    project_path = get_project_path(project_id)
    project_path.mkdir(parents=True, exist_ok=True)

    yaml_path = project_path / PROJECT_MANIFEST
    logger.info("Saving project to: %s", yaml_path)

    content = yaml.dump(
        project.model_dump(mode="json"),
        default_flow_style=False,
        allow_unicode=True,
    )
    yaml_path.write_text(content)

    logger.debug("Project saved successfully")
    return yaml_path


def load_project(project_id: str) -> Project:
    yaml_path = get_project_path(project_id) / PROJECT_MANIFEST
    logger.info("Loading project from: %s", yaml_path)

    data = yaml.safe_load(yaml_path.read_text())
    project = Project.model_validate(data)

    logger.debug("Project loaded: %s", project.name)
    return project


def save_series(series: SeriesPlan, project_id: str) -> Path:
    project_path = get_project_path(project_id)
    project_path.mkdir(parents=True, exist_ok=True)

    yaml_path = project_path / SERIES_MANIFEST
    logger.info("Saving series plan to: %s", yaml_path)

    content = yaml.dump(
        series.model_dump(),
        default_flow_style=False,
        allow_unicode=True,
    )
    yaml_path.write_text(content)

    logger.debug("Series plan saved successfully")
    return yaml_path


def load_series(project_id: str) -> SeriesPlan | None:
    yaml_path = get_project_path(project_id) / SERIES_MANIFEST
    if not yaml_path.exists():
        logger.debug("No series plan found for project: %s", project_id)
        return None

    logger.info("Loading series plan from: %s", yaml_path)

    data = yaml.safe_load(yaml_path.read_text())
    series = SeriesPlan.model_validate(data)

    logger.debug("Series plan loaded: %s", series.title)
    return series


def save_prompt(prompt: str, project_id: str) -> Path:
    project_path = get_project_path(project_id)
    project_path.mkdir(parents=True, exist_ok=True)

    prompt_path = project_path / PROMPT_FILE
    logger.info("Saving prompt to: %s", prompt_path)

    prompt_path.write_text(prompt)

    return prompt_path


def list_projects() -> list[str]:
    output_path = get_output_path()
    logger.debug("Listing projects in: %s", output_path)

    if not output_path.exists():
        return []

    projects = [
        d.name
        for d in output_path.iterdir()
        if d.is_dir() and (d / PROJECT_MANIFEST).exists()
    ]

    logger.info("Found %d projects", len(projects))
    return sorted(projects)


def project_exists(project_id: str) -> bool:
    return (get_project_path(project_id) / PROJECT_MANIFEST).exists()


def get_final_path(project_id: str) -> Path:
    final_path = get_project_path(project_id) / FINAL_DIR
    final_path.mkdir(parents=True, exist_ok=True)
    return final_path


def save_story_bible(story_bible: StoryBible, project_id: str) -> Path:
    project_path = get_project_path(project_id)
    project_path.mkdir(parents=True, exist_ok=True)

    yaml_path = project_path / STORY_BIBLE_MANIFEST
    logger.info("Saving story bible to: %s", yaml_path)

    content = yaml.dump(
        story_bible.model_dump(mode="json"),
        default_flow_style=False,
        allow_unicode=True,
    )
    yaml_path.write_text(content)

    logger.debug("Story bible saved successfully")
    return yaml_path


def load_story_bible(project_id: str) -> StoryBible | None:
    yaml_path = get_project_path(project_id) / STORY_BIBLE_MANIFEST
    if not yaml_path.exists():
        logger.debug("No story bible found for project: %s", project_id)
        return None

    logger.info("Loading story bible from: %s", yaml_path)

    data = yaml.safe_load(yaml_path.read_text())
    story_bible = StoryBible.model_validate(data)

    logger.debug("Story bible loaded for project: %s", story_bible.project)
    return story_bible


def create_story_bible(project_id: str) -> StoryBible:
    logger.info("Creating new story bible for project: %s", project_id)
    return StoryBible(project=project_id)
