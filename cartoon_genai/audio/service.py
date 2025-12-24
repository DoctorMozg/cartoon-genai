from __future__ import annotations

import io
import logging
from pathlib import Path

from pydub import AudioSegment

from cartoon_genai.audio.constants import (
    AMBIENT_DURATION_BUFFER,
    AMBIENT_FILENAME_PATTERN,
    AUDIO_DIR,
    DEFAULT_AMBIENT_VOLUME_DB,
    DEFAULT_MUSIC_VOLUME_DB,
    DEFAULT_SCENE_END_SILENCE_MS,
    DEFAULT_SFX_VOLUME_DB,
    DIALOGUE_SUFFIX,
    FADE_IN_MS,
    FADE_OUT_MS,
    MAX_SFX_DURATION_SECONDS,
    MUSIC_DURATION_BUFFER,
    MUSIC_FILENAME,
    SCENE_FILE_PATTERN,
    SFX_BLEED_MS,
    SFX_BUFFER_MS,
    SFX_FADE_OUT_MS,
    SFX_SUFFIX,
)
from cartoon_genai.audio.timing import save_timing
from cartoon_genai.commons.elevenlabs import ElevenLabsClient, get_elevenlabs_client
from cartoon_genai.groups import Group, load_group
from cartoon_genai.project import load_project, load_series
from cartoon_genai.project.schemas import GuestCharacter, Project
from cartoon_genai.project.storage import get_episode_path, get_project_path
from cartoon_genai.script.schemas import ScriptScene
from cartoon_genai.script.storage import load_script

logger = logging.getLogger(__name__)


def _get_voice_id(
    group: Group,
    character_id: str,
    guests: list[GuestCharacter] | None = None,
) -> str:
    if character_id == "narrator":
        if group.narrator is None or group.narrator.voice_id is None:
            msg = "Narrator voice_id not configured in group"
            raise ValueError(msg)
        return group.narrator.voice_id

    for char in group.characters:
        if char.id == character_id:
            if char.voice_id is None:
                msg = f"Character {character_id} has no voice_id configured"
                raise ValueError(msg)
            return char.voice_id

    if guests:
        for guest in guests:
            if guest.id == character_id:
                return guest.voice_id

    msg = f"Character not found: {character_id}"
    raise ValueError(msg)


def _get_audio_dir(project_id: str, episode_num: int | None) -> Path:
    if episode_num is not None:
        script = load_script(project_id, episode_num)
        base = get_episode_path(project_id, episode_num, script.title)
    else:
        base = get_project_path(project_id)

    audio_dir = base / AUDIO_DIR
    audio_dir.mkdir(parents=True, exist_ok=True)
    return audio_dir


def _bytes_to_audio(audio_bytes: bytes) -> AudioSegment:
    return AudioSegment.from_mp3(io.BytesIO(audio_bytes))


def _get_client_for_character(
    group: Group,
    character_id: str,
    project: Project,
) -> ElevenLabsClient:
    stability = project.voice.stability
    style = project.voice.style

    if character_id != "narrator":
        for char in group.characters:
            if char.id == character_id and char.voice_settings:
                if char.voice_settings.stability is not None:
                    stability = char.voice_settings.stability
                if char.voice_settings.style is not None:
                    style = char.voice_settings.style
                break

    return get_elevenlabs_client(stability=stability, style=style)


def generate_scene_audio(
    scene: ScriptScene,
    group: Group,
    project: Project,
    audio_dir: Path,
    guests: list[GuestCharacter] | None = None,
) -> int:
    logger.info("Generating audio for scene %d", scene.id)

    client = _get_client_for_character(group, scene.character, project)
    base_name = SCENE_FILE_PATTERN.format(scene.id)

    voice_id = _get_voice_id(group, scene.character, guests)
    dialogue_bytes, timing = client.generate_speech_with_timing(
        text=scene.text, voice_id=voice_id
    )
    dialogue = _bytes_to_audio(dialogue_bytes)

    dialogue_path = audio_dir / f"{base_name}{DIALOGUE_SUFFIX}.wav"
    dialogue.export(str(dialogue_path), format="wav")
    save_timing(timing, dialogue_path)
    logger.debug("Saved dialogue: %s", dialogue_path)

    dialogue_duration_ms = len(dialogue)
    silence_ms = project.mix.scene_end_silence_ms or DEFAULT_SCENE_END_SILENCE_MS
    sfx_target_ms = dialogue_duration_ms + SFX_BUFFER_MS + SFX_BLEED_MS
    sfx_duration = sfx_target_ms / 1000.0

    sfx_bytes = client.generate_sfx(
        prompt=scene.audio_prompt,
        duration_seconds=sfx_duration,
    )
    sfx = _bytes_to_audio(sfx_bytes)

    sfx_path = audio_dir / f"{base_name}{SFX_SUFFIX}.wav"
    sfx.export(str(sfx_path), format="wav")
    logger.debug("Saved SFX: %s", sfx_path)

    sfx_volume = project.mix.sfx_volume_db or DEFAULT_SFX_VOLUME_DB
    sfx_adjusted = sfx + sfx_volume
    sfx_adjusted = sfx_adjusted[:sfx_target_ms]
    sfx_adjusted = sfx_adjusted.fade_in(FADE_IN_MS).fade_out(SFX_FADE_OUT_MS)

    silence = AudioSegment.silent(duration=silence_ms + SFX_BLEED_MS)
    dialogue_with_tail = dialogue + silence
    mixed = dialogue_with_tail.overlay(sfx_adjusted, position=0)

    mixed = mixed.normalize()

    mixed_path = audio_dir / f"{base_name}.wav"
    mixed.export(str(mixed_path), format="wav")
    logger.info("Saved mixed audio: %s (%d ms)", mixed_path, len(mixed))

    return len(mixed)


def generate_location_ambient(
    group: Group,
    location_id: str,
    duration_seconds: float,
    audio_dir: Path,
) -> Path:
    logger.info("Generating ambient for location: %s", location_id)

    location = next((loc for loc in group.locations if loc.id == location_id), None)
    if not location or not location.ambient_prompt:
        msg = f"Location {location_id} has no ambient_prompt"
        raise ValueError(msg)

    client = get_elevenlabs_client()
    ambient_bytes = client.generate_sfx(
        prompt=location.ambient_prompt,
        duration_seconds=duration_seconds + AMBIENT_DURATION_BUFFER,
    )
    ambient = _bytes_to_audio(ambient_bytes)

    filename = AMBIENT_FILENAME_PATTERN.format(location_id)
    ambient_path = audio_dir / filename
    ambient.export(str(ambient_path), format="wav")
    logger.info("Saved ambient: %s (%d ms)", ambient_path, len(ambient))

    return ambient_path


def generate_episode_music(
    group: Group,
    duration_seconds: float,
    audio_dir: Path,
) -> Path:
    logger.info("Generating background music (%.1f seconds needed)", duration_seconds)

    if not group.music_prompt:
        msg = "Group has no music_prompt configured"
        raise ValueError(msg)

    client = get_elevenlabs_client()
    music_bytes = client.generate_sfx(
        prompt=f"{group.music_prompt}, loopable seamless",
        duration_seconds=MAX_SFX_DURATION_SECONDS,
    )
    music_chunk = _bytes_to_audio(music_bytes)

    total_duration_ms = int((duration_seconds + MUSIC_DURATION_BUFFER) * 1000)
    loops_needed = (total_duration_ms // len(music_chunk)) + 1
    music = music_chunk * loops_needed
    music = music[:total_duration_ms]
    music = music.fade_in(FADE_IN_MS).fade_out(FADE_OUT_MS)

    music_path = audio_dir / MUSIC_FILENAME
    music.export(str(music_path), format="wav")
    logger.info(
        "Saved music: %s (%d ms, looped %dx)", music_path, len(music), loops_needed
    )

    return music_path


def mix_with_ambient_and_music(
    scene_audio_path: Path,
    ambient_path: Path | None,
    music_path: Path | None,
    project: Project,
    offset_ms: int = 0,
) -> AudioSegment:
    scene = AudioSegment.from_wav(str(scene_audio_path))

    if ambient_path and ambient_path.exists():
        ambient = AudioSegment.from_wav(str(ambient_path))
        ambient_vol = project.mix.ambient_volume_db or DEFAULT_AMBIENT_VOLUME_DB
        ambient = ambient + ambient_vol
        ambient_slice = ambient[offset_ms : offset_ms + len(scene)]
        if len(ambient_slice) < len(scene):
            ambient_slice = ambient_slice * (len(scene) // len(ambient_slice) + 1)
            ambient_slice = ambient_slice[: len(scene)]
        scene = scene.overlay(ambient_slice)

    if music_path and music_path.exists():
        music = AudioSegment.from_wav(str(music_path))
        music_vol = project.mix.music_volume_db or DEFAULT_MUSIC_VOLUME_DB
        music = music + music_vol
        music_slice = music[offset_ms : offset_ms + len(scene)]
        if len(music_slice) < len(scene):
            music_slice = music_slice * (len(scene) // len(music_slice) + 1)
            music_slice = music_slice[: len(scene)]
        scene = scene.overlay(music_slice)

    return scene


def _calculate_total_duration(
    script_scenes: list[ScriptScene], audio_dir: Path
) -> float:
    total_ms = 0
    for scene in script_scenes:
        scene_path = audio_dir / f"{SCENE_FILE_PATTERN.format(scene.id)}.wav"
        if scene_path.exists():
            total_ms += get_duration_ms(scene_path)
    return total_ms / 1000.0 + 10.0


def _apply_music_to_scenes(
    script_scenes: list[ScriptScene],
    audio_dir: Path,
    music_path: Path,
    project: Project,
) -> None:
    logger.info("Applying music to %d scenes", len(script_scenes))

    offset_ms = 0
    for scene in script_scenes:
        scene_path = audio_dir / f"{SCENE_FILE_PATTERN.format(scene.id)}.wav"
        if not scene_path.exists():
            continue

        mixed = mix_with_ambient_and_music(
            scene_audio_path=scene_path,
            ambient_path=None,
            music_path=music_path,
            project=project,
            offset_ms=offset_ms,
        )

        mixed.export(str(scene_path), format="wav")
        offset_ms += len(mixed)
        logger.debug("Applied music to scene %d (offset: %d ms)", scene.id, offset_ms)


def generate_episode_audio(
    project_id: str,
    episode_num: int,
    scene_id: int | None = None,
) -> None:
    logger.info("Generating audio for episode %d of %s", episode_num, project_id)

    project = load_project(project_id)
    group = load_group(project.group)
    script = load_script(project_id, episode_num)
    series = load_series(project_id)

    guests = series.guest_characters if series else []
    audio_dir = _get_audio_dir(project_id, episode_num)

    scenes = script.scenes
    if scene_id is not None:
        scenes = [s for s in scenes if s.id == scene_id]
        if not scenes:
            msg = f"Scene {scene_id} not found"
            raise ValueError(msg)

    for scene in scenes:
        generate_scene_audio(scene, group, project, audio_dir, guests)

    if scene_id is None and group.music_prompt:
        total_duration = _calculate_total_duration(script.scenes, audio_dir)
        music_path = generate_episode_music(group, total_duration, audio_dir)
        _apply_music_to_scenes(script.scenes, audio_dir, music_path, project)

    logger.info("Audio generation complete: %d scenes", len(scenes))


def generate_standalone_audio(
    project_id: str,
    scene_id: int | None = None,
) -> None:
    logger.info("Generating audio for standalone project: %s", project_id)

    project = load_project(project_id)
    group = load_group(project.group)
    script = load_script(project_id)

    audio_dir = _get_audio_dir(project_id, None)

    scenes = script.scenes
    if scene_id is not None:
        scenes = [s for s in scenes if s.id == scene_id]
        if not scenes:
            msg = f"Scene {scene_id} not found"
            raise ValueError(msg)

    for scene in scenes:
        generate_scene_audio(scene, group, project, audio_dir)

    if scene_id is None and group.music_prompt:
        total_duration = _calculate_total_duration(script.scenes, audio_dir)
        music_path = generate_episode_music(group, total_duration, audio_dir)
        _apply_music_to_scenes(script.scenes, audio_dir, music_path, project)

    logger.info("Audio generation complete: %d scenes", len(scenes))


def get_duration_ms(audio_path: Path) -> int:
    audio = AudioSegment.from_wav(str(audio_path))
    return len(audio)
