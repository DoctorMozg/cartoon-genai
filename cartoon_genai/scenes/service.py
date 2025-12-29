from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable
from pathlib import Path

from cartoon_genai.commons.leonardo import get_leonardo_client
from cartoon_genai.groups import Group, load_group
from cartoon_genai.groups.schemas import Character
from cartoon_genai.groups.storage import get_group_path
from cartoon_genai.project import load_project, load_series
from cartoon_genai.project.schemas import GuestCharacter
from cartoon_genai.project.storage import get_episode_path, get_project_path
from cartoon_genai.scenes.constants import (
    GUEST_FILE_PATTERN,
    GUEST_NEGATIVE_PROMPT,
    GUEST_PROMPT_SUFFIX,
    GUESTS_DIR,
    SCENE_FILE_PATTERN,
    SCENE_HEIGHT,
    SCENE_NEGATIVE_PROMPT,
    SCENE_WIDTH,
    SCENES_DIR,
)
from cartoon_genai.scenes.prompt import expand_prompt
from cartoon_genai.scenes.title_card import generate_title_card_image
from cartoon_genai.scenes.validator import GenerationContext, generate_with_validation
from cartoon_genai.script.schemas import ScriptScene
from cartoon_genai.script.schemas.script import DialogueScene
from cartoon_genai.script.storage import load_script

logger = logging.getLogger(__name__)

GenerateFn = Callable[[str, str | None], Awaitable[bytes]]
_uploaded_images: dict[str, str] = {}


def _get_scenes_dir(project_id: str, episode_num: int | None) -> Path:
    if episode_num is not None:
        script = load_script(project_id, episode_num)
        base = get_episode_path(project_id, episode_num, script.title)
    else:
        base = get_project_path(project_id)

    scenes_dir = base / SCENES_DIR
    scenes_dir.mkdir(parents=True, exist_ok=True)
    return scenes_dir


async def _ensure_uploaded(image_path: Path) -> str:
    key = str(image_path)
    if key in _uploaded_images:
        logger.debug("Using cached upload: %s", image_path.name)
        return _uploaded_images[key]

    client = get_leonardo_client()
    image_id = await client.upload_image(image_path)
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


async def generate_scene_image(
    scene: ScriptScene,
    group: Group,
    scenes_dir: Path,
    guests: list[GuestCharacter] | None = None,
    guests_dir: Path | None = None,
) -> Path:
    filename = SCENE_FILE_PATTERN.format(scene.id)
    output_path = scenes_dir / filename

    if output_path.exists():
        logger.info(
            "Image already exists, skipping scene %d: %s", scene.id, output_path
        )
        return output_path

    logger.info("Generating image for scene %d", scene.id)

    expanded_prompt = expand_prompt(scene.visual_prompt, group)
    logger.debug("Expanded prompt: %s", expanded_prompt[:100])

    style_path = _get_style_image_path(group)
    style_image_id = await _ensure_uploaded(style_path)
    style_uuid = group.style.phoenix_style_uuid

    use_char_ref = scene.shot_type in ("close_up", "extreme_close_up", "medium_shot")
    char_image_id = None
    char_path = None
    if use_char_ref:
        char_path = _get_character_image_path(group, scene, guests, guests_dir)
        char_image_id = await _ensure_uploaded(char_path) if char_path else None

    def make_generate_fn(char_ref_id: str | None) -> GenerateFn:
        async def generate_fn(prompt: str, negative: str | None) -> bytes:
            client = get_leonardo_client()
            return await client.generate_image(
                prompt=prompt,
                width=SCENE_WIDTH,
                height=SCENE_HEIGHT,
                style_image_id=style_image_id,
                character_image_id=char_ref_id,
                negative_prompt=negative,
                style_uuid=style_uuid,
            )

        return generate_fn

    escalate_fn = None
    if not char_image_id:

        async def escalate_fn(recommended_char_id: str | None) -> GenerateFn:
            path = _resolve_escalation_char_path(
                recommended_char_id, group, scene, guests, guests_dir
            )
            if path:
                char_id = await _ensure_uploaded(path)
                logger.info("Escalation: char ref %s", path.name)
                return make_generate_fn(char_id)
            return make_generate_fn(None)

    is_narrator = isinstance(scene, DialogueScene) and scene.character == "narrator"
    char_desc = _get_character_description(group, scene, guests)
    scene_desc = scene.description if scene.description else None

    gen_ctx = GenerationContext(
        output_path=output_path,
        expanded_prompt=expanded_prompt,
        generate_fn=make_generate_fn(char_image_id),
        negative_prompt=SCENE_NEGATIVE_PROMPT,
        scene_description=scene_desc,
        character_description=char_desc,
        escalate_fn=escalate_fn,
        is_narrator_scene=is_narrator,
    )
    result = await generate_with_validation(gen_ctx)
    logger.info(
        "Scene %d complete: score=%s, attempt=%d",
        scene.id,
        result.score.value,
        result.attempt,
    )
    return result.path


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

    style_image_id = await _ensure_uploaded(style_path)

    filename = GUEST_FILE_PATTERN.format(guest.id)
    output_path = guests_dir / filename

    style_uuid = group.style.phoenix_style_uuid

    async def generate_fn(gen_prompt: str, negative: str | None) -> bytes:
        client = get_leonardo_client()
        return await client.generate_image(
            prompt=gen_prompt,
            width=SCENE_WIDTH,
            height=SCENE_HEIGHT,
            style_image_id=style_image_id,
            negative_prompt=negative,
            style_uuid=style_uuid,
        )

    gen_ctx = GenerationContext(
        output_path=output_path,
        expanded_prompt=prompt,
        generate_fn=generate_fn,
        negative_prompt=GUEST_NEGATIVE_PROMPT,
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

    for scene in scenes:
        await generate_scene_image(scene, group, scenes_dir, guests, guests_dir)

    logger.info("Scene generation complete: %d scenes", len(scenes))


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

    for scene in scenes:
        await generate_scene_image(scene, group, scenes_dir)

    logger.info("Scene generation complete: %d scenes", len(scenes))
