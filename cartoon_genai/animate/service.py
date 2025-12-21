from __future__ import annotations

import logging
from pathlib import Path

from runwayml import TaskFailedError

from cartoon_genai.animate.constants import (
    CLIP_FILE_PATTERN,
    CLIPS_DIR,
    DURATION_LONG,
    DURATION_SHORT,
    RATIO_VERTICAL,
)
from cartoon_genai.audio.service import get_duration_ms
from cartoon_genai.commons.runway import (
    download_video,
    get_runway_client,
    image_to_base64_uri,
)
from cartoon_genai.project import load_project
from cartoon_genai.project.storage import get_episode_path, get_project_path
from cartoon_genai.scenes.constants import SCENE_FILE_PATTERN, SCENES_DIR
from cartoon_genai.script.schemas import ScriptScene
from cartoon_genai.script.storage import load_script
from cartoon_genai.settings import settings

logger = logging.getLogger(__name__)

AUDIO_DIR = "audio"
AUDIO_FILE_PATTERN = "scene_{:03d}.wav"


def _get_clips_dir(project_id: str, episode_num: int | None) -> Path:
    if episode_num is not None:
        script = load_script(project_id, episode_num)
        base = get_episode_path(project_id, episode_num, script.title)
    else:
        base = get_project_path(project_id)

    clips_dir = base / CLIPS_DIR
    clips_dir.mkdir(parents=True, exist_ok=True)
    return clips_dir


def _get_runway_duration(audio_duration_ms: int) -> int:
    duration_sec = audio_duration_ms / 1000
    if duration_sec <= DURATION_SHORT:
        return DURATION_SHORT
    return DURATION_LONG


def _get_audio_path(base_path: Path, scene_id: int) -> Path:
    return base_path / AUDIO_DIR / AUDIO_FILE_PATTERN.format(scene_id)


def _get_scene_image_path(base_path: Path, scene_id: int) -> Path:
    return base_path / SCENES_DIR / SCENE_FILE_PATTERN.format(scene_id)


def generate_scene_clip(
    scene: ScriptScene,
    base_path: Path,
    clips_dir: Path,
) -> Path:
    logger.info("Generating video clip for scene %d", scene.id)

    audio_path = _get_audio_path(base_path, scene.id)
    if not audio_path.exists():
        msg = f"Audio file not found: {audio_path}"
        raise FileNotFoundError(msg)

    image_path = _get_scene_image_path(base_path, scene.id)
    if not image_path.exists():
        msg = f"Scene image not found: {image_path}"
        raise FileNotFoundError(msg)

    audio_duration_ms = get_duration_ms(audio_path)
    runway_duration = _get_runway_duration(audio_duration_ms)
    logger.debug(
        "Audio duration: %dms, Runway duration: %ds",
        audio_duration_ms,
        runway_duration,
    )

    image_uri = image_to_base64_uri(image_path)
    motion_prompt = scene.motion_prompt or "subtle camera movement"

    client = get_runway_client()
    logger.info("Submitting to Runway: %s", motion_prompt[:50])

    try:
        task = client.image_to_video.create(
            model=settings.runway_model,
            prompt_image=image_uri,
            prompt_text=motion_prompt,
            duration=runway_duration,
            ratio=RATIO_VERTICAL,
        ).wait_for_task_output()

        video_url = task.output[0]
        logger.info("Runway task complete, downloading video")

        video_bytes = download_video(video_url)

        clip_filename = CLIP_FILE_PATTERN.format(scene.id)
        clip_path = clips_dir / clip_filename
        clip_path.write_bytes(video_bytes)

        logger.info("Saved clip: %s", clip_path)
        return clip_path

    except TaskFailedError as e:
        logger.exception("Runway task failed for scene %d: %s", scene.id, e)
        raise


def generate_episode_clips(
    project_id: str,
    episode_num: int,
    scene_id: int | None = None,
) -> None:
    logger.info("Generating clips for episode %d of %s", episode_num, project_id)

    load_project(project_id)
    script = load_script(project_id, episode_num)
    base_path = get_episode_path(project_id, episode_num, script.title)
    clips_dir = _get_clips_dir(project_id, episode_num)

    scenes = script.scenes
    if scene_id is not None:
        scenes = [s for s in scenes if s.id == scene_id]
        if not scenes:
            msg = f"Scene {scene_id} not found"
            raise ValueError(msg)

    for scene in scenes:
        generate_scene_clip(scene, base_path, clips_dir)

    logger.info("Clip generation complete: %d clips", len(scenes))


def generate_standalone_clips(
    project_id: str,
    scene_id: int | None = None,
) -> None:
    logger.info("Generating clips for standalone project: %s", project_id)

    load_project(project_id)
    script = load_script(project_id)
    base_path = get_project_path(project_id)
    clips_dir = _get_clips_dir(project_id, None)

    scenes = script.scenes
    if scene_id is not None:
        scenes = [s for s in scenes if s.id == scene_id]
        if not scenes:
            msg = f"Scene {scene_id} not found"
            raise ValueError(msg)

    for scene in scenes:
        generate_scene_clip(scene, base_path, clips_dir)

    logger.info("Clip generation complete: %d clips", len(scenes))

