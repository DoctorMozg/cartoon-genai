from __future__ import annotations

import logging
from pathlib import Path

from cartoon_genai.commons.recraft import (
    ImageGenerationRequest,
    get_recraft_client,
)
from cartoon_genai.groups import Group, load_group
from cartoon_genai.groups.storage import get_group_path
from cartoon_genai.project import load_project, load_series
from cartoon_genai.project.schemas import GuestCharacter
from cartoon_genai.project.storage import get_episode_path, get_project_path
from cartoon_genai.scenes.constants import (
    SCENE_FILE_PATTERN,
    SCENE_NEGATIVE_PROMPT,
    SCENES_DIR,
)
from cartoon_genai.scenes.prompt import expand_prompt
from cartoon_genai.script.schemas import ScriptScene
from cartoon_genai.script.storage import load_script

logger = logging.getLogger(__name__)


def _get_scenes_dir(project_id: str, episode_num: int | None) -> Path:
    if episode_num is not None:
        script = load_script(project_id, episode_num)
        base = get_episode_path(project_id, episode_num, script.title)
    else:
        base = get_project_path(project_id)

    scenes_dir = base / SCENES_DIR
    scenes_dir.mkdir(parents=True, exist_ok=True)
    return scenes_dir


def _get_style_image(group: Group, scene: ScriptScene) -> str:
    if scene.establishing_shot:
        if group.style and group.style.location_style_image:
            return group.style.location_style_image
        return "location_style.png"

    for char in group.characters:
        if char.id == scene.character and char.image:
            return char.image

    if group.style and group.style.character_style_image:
        return group.style.character_style_image

    return "character_style.png"


def _create_style_id(group: Group, scene: ScriptScene) -> str:
    client = get_recraft_client()
    group_path = get_group_path(group.id)

    style_image = _get_style_image(group, scene)
    style_path = str(group_path / style_image)
    logger.info(
        "Creating style from: %s (establishing: %s)",
        style_path,
        scene.establishing_shot,
    )

    created_style = client.create_style(style_path)
    return created_style.id


def generate_scene_image(
    scene: ScriptScene,
    group: Group,
    scenes_dir: Path,
    guests: list[GuestCharacter] | None = None,
) -> Path:
    logger.info("Generating image for scene %d", scene.id)

    prompt = expand_prompt(scene.visual_prompt, group, guests)
    logger.debug("Expanded prompt: %s", prompt[:100])

    style_id = _create_style_id(group, scene)

    client = get_recraft_client()
    request = ImageGenerationRequest(
        prompt=prompt,
        style_id=style_id,
        negative_prompt=SCENE_NEGATIVE_PROMPT,
    )

    result = client.generate_image(request)
    image_bytes = client.download_image(result.url)

    filename = SCENE_FILE_PATTERN.format(scene.id)
    image_path = scenes_dir / filename
    image_path.write_bytes(image_bytes)

    logger.info("Saved scene image: %s", image_path)
    return image_path


def generate_episode_scenes(
    project_id: str,
    episode_num: int,
    scene_id: int | None = None,
) -> None:
    logger.info("Generating scenes for episode %d of %s", episode_num, project_id)

    project = load_project(project_id)
    group = load_group(project.group)
    script = load_script(project_id, episode_num)
    series = load_series(project_id)

    guests = series.guest_characters if series else []
    scenes_dir = _get_scenes_dir(project_id, episode_num)

    scenes = script.scenes
    if scene_id is not None:
        scenes = [s for s in scenes if s.id == scene_id]
        if not scenes:
            msg = f"Scene {scene_id} not found"
            raise ValueError(msg)

    for scene in scenes:
        generate_scene_image(scene, group, scenes_dir, guests)

    logger.info("Scene generation complete: %d scenes", len(scenes))


def generate_standalone_scenes(
    project_id: str,
    scene_id: int | None = None,
) -> None:
    logger.info("Generating scenes for standalone project: %s", project_id)

    project = load_project(project_id)
    group = load_group(project.group)
    script = load_script(project_id)

    scenes_dir = _get_scenes_dir(project_id, None)

    scenes = script.scenes
    if scene_id is not None:
        scenes = [s for s in scenes if s.id == scene_id]
        if not scenes:
            msg = f"Scene {scene_id} not found"
            raise ValueError(msg)

    for scene in scenes:
        generate_scene_image(scene, group, scenes_dir)

    logger.info("Scene generation complete: %d scenes", len(scenes))
