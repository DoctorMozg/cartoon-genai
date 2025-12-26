from __future__ import annotations

import logging
from pathlib import Path

from pydub import AudioSegment

from cartoon_genai.animate.constants import (
    CLIP_FILE_PATTERN,
    CLIPS_DIR,
    DEFAULT_MOTION,
    MOTION_NEGATIVE,
    MOTION_PREFIX,
    MOTION_SUFFIX,
)
from cartoon_genai.audio.constants import AUDIO_DIR
from cartoon_genai.audio.constants import SCENE_FILE_PATTERN as AUDIO_PATTERN
from cartoon_genai.diffusion import generate_video
from cartoon_genai.project import load_project
from cartoon_genai.project.storage import get_episode_path, get_project_path
from cartoon_genai.scenes.constants import SCENE_FILE_PATTERN, SCENES_DIR
from cartoon_genai.script.schemas import ScriptScene
from cartoon_genai.script.storage import load_script

logger = logging.getLogger(__name__)


def _get_clips_dir(project_id: str, episode_num: int | None) -> Path:
    if episode_num is not None:
        script = load_script(project_id, episode_num)
        base = get_episode_path(project_id, episode_num, script.title)
    else:
        base = get_project_path(project_id)

    clips_dir = base / CLIPS_DIR
    clips_dir.mkdir(parents=True, exist_ok=True)
    return clips_dir


def _get_scene_image_path(base_path: Path, scene_id: int) -> Path:
    return base_path / SCENES_DIR / SCENE_FILE_PATTERN.format(scene_id)


def _get_audio_duration(base_path: Path, scene_id: int) -> float | None:
    audio_path = base_path / AUDIO_DIR / f"{AUDIO_PATTERN.format(scene_id)}.wav"
    if not audio_path.exists():
        logger.warning("Audio not found for scene %d, using default duration", scene_id)
        return None
    audio = AudioSegment.from_wav(audio_path)
    return len(audio) / 1000.0


def generate_scene_clip(
    scene: ScriptScene,
    base_path: Path,
    clips_dir: Path,
    inference_steps: int | None = None,
    draft_mode: bool = False,
) -> Path:
    clip_filename = CLIP_FILE_PATTERN.format(scene.id)
    clip_path = clips_dir / clip_filename

    if clip_path.exists():
        logger.info("Clip already exists, skipping scene %d: %s", scene.id, clip_path)
        return clip_path

    logger.info("Generating video clip for scene %d", scene.id)

    image_path = _get_scene_image_path(base_path, scene.id)
    if not image_path.exists():
        msg = f"Scene image not found: {image_path}"
        raise FileNotFoundError(msg)

    base_motion = scene.motion_prompt or DEFAULT_MOTION
    motion_prompt = f"{MOTION_PREFIX}{base_motion}{MOTION_SUFFIX}"

    target_duration = _get_audio_duration(base_path, scene.id)

    params: dict[str, object] = {
        "image_path": image_path,
        "prompt": motion_prompt,
        "negative_prompt": MOTION_NEGATIVE,
        "output_path": clip_path,
        "target_duration": target_duration,
        "seed": scene.id,
        "draft_mode": draft_mode,
    }
    if inference_steps is not None:
        params["inference_steps"] = inference_steps

    generate_video(**params)  # type: ignore[arg-type]

    logger.info("Saved clip: %s", clip_path)
    return clip_path


def generate_episode_clips(
    project_id: str,
    episode_num: int,
    scene_id: int | None = None,
) -> None:
    logger.info("Generating clips for episode %d of %s", episode_num, project_id)

    project = load_project(project_id)
    script = load_script(project_id, episode_num)
    base_path = get_episode_path(project_id, episode_num, script.title)
    clips_dir = _get_clips_dir(project_id, episode_num)

    scenes = script.scenes
    if scene_id is not None:
        scenes = [s for s in scenes if s.id == scene_id]
        if not scenes:
            msg = f"Scene {scene_id} not found"
            raise ValueError(msg)

    draft_mode = project.diffusion.draft_mode
    mode = "DRAFT (static)" if draft_mode else "QUALITY"
    logger.info("Diffusion mode: %s", mode)

    for scene in scenes:
        generate_scene_clip(
            scene, base_path, clips_dir, project.diffusion.quality_steps, draft_mode
        )

    logger.info("Clip generation complete: %d clips", len(scenes))


def generate_standalone_clips(
    project_id: str,
    scene_id: int | None = None,
) -> None:
    logger.info("Generating clips for standalone project: %s", project_id)

    project = load_project(project_id)
    script = load_script(project_id)
    base_path = get_project_path(project_id)
    clips_dir = _get_clips_dir(project_id, None)

    scenes = script.scenes
    if scene_id is not None:
        scenes = [s for s in scenes if s.id == scene_id]
        if not scenes:
            msg = f"Scene {scene_id} not found"
            raise ValueError(msg)

    draft_mode = project.diffusion.draft_mode
    mode = "DRAFT (static)" if draft_mode else "QUALITY"
    logger.info("Diffusion mode: %s", mode)

    for scene in scenes:
        generate_scene_clip(
            scene, base_path, clips_dir, project.diffusion.quality_steps, draft_mode
        )

    logger.info("Clip generation complete: %d clips", len(scenes))
