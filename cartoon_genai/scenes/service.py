from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path

from cartoon_genai.agents.cameraman_agent import (
    CameramanContext,
    generate_scene_visuals,
)
from cartoon_genai.cameraman.schemas import SceneVisuals, ShotType
from cartoon_genai.cameraman.service import (
    SceneGenerationContext,
    generate_scene_with_cameraman,
)
from cartoon_genai.cameraman.storage import load_visuals, save_scene_visuals
from cartoon_genai.flux import ImageParams, get_flux_client, unload_flux_models
from cartoon_genai.groups import Group, load_group
from cartoon_genai.groups.schemas import Character
from cartoon_genai.groups.storage import get_group_path
from cartoon_genai.project import load_project, load_series
from cartoon_genai.project.schemas import GuestCharacter
from cartoon_genai.project.storage import get_episode_path, get_project_path
from cartoon_genai.scenes.constants import (
    GUEST_FILE_PATTERN,
    GUEST_PROMPT_SUFFIX,
    GUESTS_DIR,
    SCENE_FILE_PATTERN,
    SCENE_HEIGHT,
    SCENE_WIDTH,
    SCENES_DIR,
)
from cartoon_genai.scenes.title_card import generate_title_card_image
from cartoon_genai.scenes.validator import GenerationContext, generate_with_validation
from cartoon_genai.script.schemas import ScriptScene
from cartoon_genai.script.schemas.script import DialogueScene
from cartoon_genai.script.storage import load_script

logger = logging.getLogger(__name__)

GenerateFn = Callable[[str, str | None], Awaitable[bytes]]
_uploaded_images: dict[str, str] = {}


@dataclass
class SceneImageContext:
    scene: ScriptScene
    group: Group
    scenes_dir: Path
    all_scenes: list[ScriptScene]
    project_id: str
    title: str
    episode_num: int | None = None
    guests: list[GuestCharacter] = field(default_factory=list)
    guests_dir: Path | None = None
    previous_visuals: list[SceneVisuals] = field(default_factory=list)


def _get_existing_visuals(
    project_id: str, episode_num: int | None, title: str
) -> list[SceneVisuals]:
    visuals = load_visuals(project_id, episode_num, title)
    return visuals.scenes if visuals else []


def _get_scenes_dir(project_id: str, episode_num: int | None) -> Path:
    if episode_num is not None:
        script = load_script(project_id, episode_num)
        base = get_episode_path(project_id, episode_num, script.title)
    else:
        base = get_project_path(project_id)

    scenes_dir = base / SCENES_DIR
    scenes_dir.mkdir(parents=True, exist_ok=True)
    return scenes_dir


def _ensure_uploaded(image_path: Path) -> str:
    key = str(image_path)
    if key in _uploaded_images:
        logger.debug("Using cached upload: %s", image_path.name)
        return _uploaded_images[key]

    client = get_flux_client()
    image_id = client.upload_image(image_path)
    _uploaded_images[key] = image_id
    return image_id


def _get_style_image_path(group: Group) -> Path:
    group_path = get_group_path(group.id)
    style_img = group.style.location_style_image or "location_style.png"
    return group_path / style_img


def _get_pov_character(group: Group) -> Character | None:
    if not group.pov or not group.pov.character_id:
        return None
    for char in group.characters:
        if char.id == group.pov.character_id:
            return char
    return None


def _get_character_image_path(
    group: Group,
    scene: ScriptScene,
    guests: list[GuestCharacter] | None = None,
    guests_dir: Path | None = None,
    use_pov_for_narrator: bool = True,
) -> Path | None:
    if not isinstance(scene, DialogueScene):
        return None

    group_path = get_group_path(group.id)

    if scene.character == "narrator":
        if use_pov_for_narrator:
            pov_char = _get_pov_character(group)
            if pov_char and pov_char.image:
                return group_path / pov_char.image
        return None

    for char in group.characters:
        if char.id == scene.character and char.image:
            return group_path / char.image

    if guests and guests_dir:
        for guest in guests:
            if guest.id == scene.character and guest.image:
                return guests_dir / guest.image

    return None


def _format_character_description(
    char_id: str, name: str, description: str, visual: str | None
) -> str:
    parts = [f"[{char_id}] {name}: {description}"]
    if visual:
        parts.append(f"Visual: {visual}")
    return "\n".join(parts)


def _get_all_characters_description(
    group: Group, guests: list[GuestCharacter] | None = None
) -> str:
    entries = [
        _format_character_description(c.id, c.name, c.description, c.visual_prompt)
        for c in group.characters
    ]
    if guests:
        entries.extend(
            _format_character_description(g.id, g.name, g.description, g.visual_prompt)
            for g in guests
        )
    return "\n\n".join(entries)


def _find_character_image_by_id(
    char_id: str | None,
    group: Group,
    guests: list[GuestCharacter] | None = None,
    guests_dir: Path | None = None,
) -> Path | None:
    if not char_id:
        return None
    group_path = get_group_path(group.id)
    for char in group.characters:
        if char.id == char_id and char.image:
            return group_path / char.image
    if guests and guests_dir:
        for guest in guests:
            if guest.id == char_id and guest.image:
                return guests_dir / guest.image
    return None


def _resolve_escalation_char_path(
    recommended_char_id: str | None,
    group: Group,
    scene: ScriptScene,
    guests: list[GuestCharacter] | None,
    guests_dir: Path | None,
) -> Path | None:
    path = _find_character_image_by_id(recommended_char_id, group, guests, guests_dir)
    if path:
        return path
    path = _get_character_image_path(group, scene, guests, guests_dir)
    if path:
        return path
    pov_char = _get_pov_character(group)
    if pov_char and pov_char.image:
        return get_group_path(group.id) / pov_char.image
    return None


def _get_character_description(
    group: Group,
    scene: ScriptScene,
    guests: list[GuestCharacter] | None = None,
) -> str | None:
    if not isinstance(scene, DialogueScene):
        return None

    if scene.character == "narrator":
        return _get_all_characters_description(group, guests)

    for char in group.characters:
        if char.id == scene.character:
            return _format_character_description(
                char.id, char.name, char.description, char.visual_prompt
            )

    if guests:
        for guest in guests:
            if guest.id == scene.character:
                return _format_character_description(
                    guest.id, guest.name, guest.description, guest.visual_prompt
                )

    return None


def _create_image_generator(
    group: Group,
    guests: list[GuestCharacter] | None,
    guests_dir: Path | None,
    style_image_id: str,
) -> Callable[[str, ShotType, bool, float, float, ScriptScene], Awaitable[bytes]]:
    async def generate_image(
        prompt: str,
        _shot_type: ShotType,
        use_char_ref: bool,
        char_ref_power: float,
        style_weight: float,
        scene: ScriptScene,
    ) -> bytes:
        char_image_id = None

        if use_char_ref:
            char_path = _get_character_image_path(group, scene, guests, guests_dir)
            if char_path:
                char_image_id = _ensure_uploaded(char_path)

        client = get_flux_client()
        params = ImageParams(
            prompt=prompt,
            width=SCENE_WIDTH,
            height=SCENE_HEIGHT,
            style_image_id=style_image_id,
            style_scale=style_weight,
            character_image_id=char_image_id,
            character_scale=char_ref_power,
        )
        return await client.generate_image(params)

    return generate_image


CONTEXT_WINDOW = 3


async def _generate_visuals_only(ctx: SceneImageContext) -> SceneVisuals:
    scene_idx = next(i for i, s in enumerate(ctx.all_scenes) if s.id == ctx.scene.id)
    start = max(0, scene_idx - CONTEXT_WINDOW)
    end = min(len(ctx.all_scenes), scene_idx + CONTEXT_WINDOW + 1)

    cam_ctx = CameramanContext(
        group=ctx.group,
        scene=ctx.scene,
        previous_scenes=ctx.all_scenes[start:scene_idx],
        next_scenes=ctx.all_scenes[scene_idx + 1 : end],
        guests=ctx.guests,
        previous_visuals=ctx.previous_visuals[-CONTEXT_WINDOW:],
    )
    return await generate_scene_visuals(cam_ctx)


async def generate_scene_image(ctx: SceneImageContext) -> tuple[SceneVisuals, Path]:
    filename = SCENE_FILE_PATTERN.format(ctx.scene.id)
    output_path = ctx.scenes_dir / filename

    if output_path.exists():
        logger.info(
            "Image already exists, skipping scene %d: %s", ctx.scene.id, output_path
        )
        existing = _get_existing_visuals(ctx.project_id, ctx.episode_num, ctx.title)
        for v in existing:
            if v.scene_id == ctx.scene.id:
                return v, output_path

        visuals = await _generate_visuals_only(ctx)
        save_scene_visuals(visuals, ctx.project_id, ctx.episode_num, ctx.title)
        logger.info("Generated visuals for existing scene %d", ctx.scene.id)
        return visuals, output_path

    logger.info("Generating image for scene %d", ctx.scene.id)

    style_path = _get_style_image_path(ctx.group)
    style_image_id = _ensure_uploaded(style_path)

    generate_image_fn = _create_image_generator(
        ctx.group, ctx.guests, ctx.guests_dir, style_image_id
    )

    gen_ctx = SceneGenerationContext(
        scene=ctx.scene,
        group=ctx.group,
        all_scenes=ctx.all_scenes,
        generate_image_fn=generate_image_fn,
        output_path=output_path,
        guests=ctx.guests,
        previous_visuals=ctx.previous_visuals,
    )
    visuals, path = await generate_scene_with_cameraman(gen_ctx)

    save_scene_visuals(visuals, ctx.project_id, ctx.episode_num, ctx.title)
    logger.info("Scene %d complete: %s", ctx.scene.id, visuals.shot_type)
    return visuals, path


def _get_guests_dir(project_id: str) -> Path:
    base = get_project_path(project_id)
    guests_dir = base / GUESTS_DIR
    guests_dir.mkdir(parents=True, exist_ok=True)
    return guests_dir


async def _generate_guest_image(
    guest: GuestCharacter,
    group: Group,
    guests_dir: Path,
) -> str:
    logger.info("Generating image for guest: %s", guest.id)

    prompt = f"{guest.visual_prompt}, {GUEST_PROMPT_SUFFIX}"
    group_path = get_group_path(group.id)
    style_path = group_path / (
        group.style.character_style_image or "character_style.png"
    )

    style_image_id = _ensure_uploaded(style_path)

    filename = GUEST_FILE_PATTERN.format(guest.id)
    output_path = guests_dir / filename

    async def generate_fn(gen_prompt: str) -> bytes:
        client = get_flux_client()
        params = ImageParams(
            prompt=gen_prompt,
            width=SCENE_WIDTH,
            height=SCENE_HEIGHT,
            style_image_id=style_image_id,
        )
        return await client.generate_image(params)

    gen_ctx = GenerationContext(
        output_path=output_path,
        expanded_prompt=prompt,
        generate_fn=generate_fn,
    )
    result = await generate_with_validation(gen_ctx)
    logger.info(
        "Guest %s complete: score=%s, attempt=%d",
        guest.id,
        result.score.value,
        result.attempt,
    )

    return filename


async def _ensure_guest_images(
    guests: list[GuestCharacter],
    episode_guests: list[str],
    group: Group,
    guests_dir: Path,
) -> None:
    for guest in guests:
        if guest.id not in episode_guests:
            continue

        image_path = guests_dir / GUEST_FILE_PATTERN.format(guest.id)
        if image_path.exists():
            guest.image = GUEST_FILE_PATTERN.format(guest.id)
            logger.debug("Guest image exists: %s", image_path)
            continue

        guest.image = await _generate_guest_image(guest, group, guests_dir)


async def generate_episode_scenes(
    project_id: str,
    episode_num: int,
    scene_id: int | None = None,
) -> None:
    logger.info("Generating scenes for episode %d of %s", episode_num, project_id)

    project = load_project(project_id)
    group = load_group(project.group)
    script = load_script(project_id, episode_num)
    series = load_series(project_id)

    guests: list[GuestCharacter] = []
    episode_guests: list[str] = []
    guests_dir: Path | None = None

    if series:
        guests = series.guest_characters
        episode = next((e for e in series.episodes if e.number == episode_num), None)
        episode_guests = episode.guests if episode else []

        if guests and episode_guests:
            guests_dir = _get_guests_dir(project_id)
            await _ensure_guest_images(guests, episode_guests, group, guests_dir)

    scenes_dir = _get_scenes_dir(project_id, episode_num)
    base_path = scenes_dir.parent

    if scene_id is None and script.title_card:
        await generate_title_card_image(script.title_card, group, base_path)

    scenes = script.scenes
    if scene_id is not None:
        scenes = [s for s in scenes if s.id == scene_id]
        if not scenes:
            msg = f"Scene {scene_id} not found"
            raise ValueError(msg)

    all_scenes = script.scenes
    previous_visuals: list[SceneVisuals] = _get_existing_visuals(
        project_id, episode_num, script.title
    )

    for scene in scenes:
        ctx = SceneImageContext(
            scene=scene,
            group=group,
            scenes_dir=scenes_dir,
            all_scenes=all_scenes,
            project_id=project_id,
            title=script.title,
            episode_num=episode_num,
            guests=guests or [],
            guests_dir=guests_dir,
            previous_visuals=previous_visuals,
        )
        visuals, _ = await generate_scene_image(ctx)
        if visuals.scene_id not in [v.scene_id for v in previous_visuals]:
            previous_visuals.append(visuals)

    logger.info("Scene generation complete: %d scenes", len(scenes))
    logger.info("Unloading Flux models and clearing CUDA memory")
    _uploaded_images.clear()
    unload_flux_models()


async def generate_standalone_scenes(
    project_id: str,
    scene_id: int | None = None,
) -> None:
    logger.info("Generating scenes for standalone project: %s", project_id)

    project = load_project(project_id)
    group = load_group(project.group)
    script = load_script(project_id)

    scenes_dir = _get_scenes_dir(project_id, None)
    base_path = scenes_dir.parent

    if scene_id is None and script.title_card:
        await generate_title_card_image(script.title_card, group, base_path)

    scenes = script.scenes
    if scene_id is not None:
        scenes = [s for s in scenes if s.id == scene_id]
        if not scenes:
            msg = f"Scene {scene_id} not found"
            raise ValueError(msg)

    all_scenes = script.scenes
    previous_visuals: list[SceneVisuals] = _get_existing_visuals(
        project_id, None, script.title
    )

    for scene in scenes:
        ctx = SceneImageContext(
            scene=scene,
            group=group,
            scenes_dir=scenes_dir,
            all_scenes=all_scenes,
            project_id=project_id,
            title=script.title,
            previous_visuals=previous_visuals,
        )
        visuals, _ = await generate_scene_image(ctx)
        if visuals.scene_id not in [v.scene_id for v in previous_visuals]:
            previous_visuals.append(visuals)

    logger.info("Scene generation complete: %d scenes", len(scenes))
    logger.info("Unloading Flux models and clearing CUDA memory")
    _uploaded_images.clear()
    unload_flux_models()
