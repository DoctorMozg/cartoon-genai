from __future__ import annotations

import io
import logging
from dataclasses import dataclass, field
from pathlib import Path

from pydub import AudioSegment

from cartoon_genai.audio.constants import (
    AMBIENT_DURATION_BUFFER,
    AMBIENT_FILENAME_PATTERN,
    AUDIO_DIR,
    BASE_SUFFIX,
    DEFAULT_ESTABLISHING_DURATION_S,
    DEFAULT_SCENE_END_SILENCE_MS,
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
from cartoon_genai.audio.mixer import AudioMixer, limit_peaks, normalize_to_target
from cartoon_genai.audio.timing import save_timing
from cartoon_genai.cameraman.storage import load_visuals
from cartoon_genai.commons.elevenlabs import ElevenLabsClient, get_elevenlabs_client
from cartoon_genai.groups import Group, load_group
from cartoon_genai.project import load_project, load_series
from cartoon_genai.project.schemas import GuestCharacter, Project
from cartoon_genai.project.storage import get_episode_path, get_project_path
from cartoon_genai.script.schemas import ScriptScene
from cartoon_genai.script.schemas.script import (
    DialogueScene,
    EffectScene,
    EstablishingScene,
)
from cartoon_genai.script.storage import load_script

logger = logging.getLogger(__name__)

DEFAULT_AUDIO_PROMPT = "Subtle ambient sounds"


@dataclass
class SceneAudioContext:
    scene: DialogueScene | EstablishingScene
    group: Group
    project: Project
    audio_dir: Path
    guests: list[GuestCharacter] = field(default_factory=list)
    audio_prompt: str | None = None


def _get_audio_prompt_from_visuals(
    scene_id: int,
    project_id: str,
    episode_num: int | None,
    title: str,
) -> str:
    visuals = load_visuals(project_id, episode_num, title)
    if visuals:
        for scene in visuals.scenes:
            if scene.scene_id == scene_id:
                return scene.audio_prompt
    return DEFAULT_AUDIO_PROMPT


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


def _generate_sfx(
    prompt: str,
    duration_seconds: float,
    client: ElevenLabsClient,
) -> AudioSegment:
    sfx_bytes = client.generate_sfx(prompt=prompt, duration_seconds=duration_seconds)
    return _bytes_to_audio(sfx_bytes)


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


def generate_scene_audio(ctx: SceneAudioContext) -> int:
    logger.info("Generating audio for scene %d", ctx.scene.id)

    character_id = (
        ctx.scene.character if isinstance(ctx.scene, DialogueScene) else "narrator"
    )
    client = _get_client_for_character(ctx.group, character_id, ctx.project)
    base_name = SCENE_FILE_PATTERN.format(ctx.scene.id)

    has_dialogue = bool(ctx.scene.text and ctx.scene.text.strip())

    if has_dialogue:
        voice_id = _get_voice_id(ctx.group, character_id, ctx.guests)
        dialogue_bytes, timing = client.generate_speech_with_timing(
            text=ctx.scene.text, voice_id=voice_id
        )
        dialogue = _bytes_to_audio(dialogue_bytes)
        dialogue = normalize_to_target(dialogue, ctx.project.mix.normalize_target_db)
    else:
        dialogue = None
        timing = None

    silence_ms = ctx.project.mix.scene_end_silence_ms or DEFAULT_SCENE_END_SILENCE_MS

    if has_dialogue and dialogue is not None and timing is not None:
        dialogue_path = ctx.audio_dir / f"{base_name}{DIALOGUE_SUFFIX}.wav"
        dialogue.export(str(dialogue_path), format="wav")
        save_timing(timing, dialogue_path)
        logger.debug("Saved dialogue: %s", dialogue_path)

        dialogue_duration_ms = len(dialogue)
        sfx_target_ms = dialogue_duration_ms + SFX_BUFFER_MS + SFX_BLEED_MS
    else:
        sfx_target_ms = int(DEFAULT_ESTABLISHING_DURATION_S * 1000)

    sfx_duration = sfx_target_ms / 1000.0
    sfx_prompt = ctx.audio_prompt or DEFAULT_AUDIO_PROMPT
    sfx = _generate_sfx(sfx_prompt, sfx_duration, client)
    sfx = normalize_to_target(sfx, ctx.project.mix.normalize_target_db)

    sfx_path = ctx.audio_dir / f"{base_name}{SFX_SUFFIX}.wav"
    sfx.export(str(sfx_path), format="wav")
    logger.debug("Saved SFX: %s", sfx_path)

    sfx_for_mix = sfx[:sfx_target_ms]
    sfx_for_mix = sfx_for_mix.fade_in(FADE_IN_MS).fade_out(SFX_FADE_OUT_MS)

    if has_dialogue and dialogue is not None:
        mixer = AudioMixer(
            dialogue_volume_db=ctx.project.mix.dialogue_volume_db,
            sfx_volume_db=ctx.project.mix.sfx_volume_db,
            normalize_target_db=ctx.project.mix.normalize_target_db,
            mix_target_db=ctx.project.mix.mix_target_db,
            max_peak_db=ctx.project.mix.max_peak_db,
        )
        silence = AudioSegment.silent(duration=silence_ms)
        dialogue_with_tail = dialogue + silence
        mixed = mixer.mix_scene(dialogue=dialogue_with_tail, sfx=sfx_for_mix)
    else:
        silence = AudioSegment.silent(duration=silence_ms)
        mixed = sfx_for_mix + silence

    base_path = ctx.audio_dir / f"{base_name}{BASE_SUFFIX}.wav"
    mixed.export(str(base_path), format="wav")
    logger.info("Saved base audio: %s (%d ms)", base_path, len(mixed))

    return len(mixed)


def generate_effect_audio(
    scene: EffectScene,
    project: Project,
    audio_dir: Path,
    audio_prompt: str | None = None,
) -> int:
    logger.info(
        "Generating effect audio for scene %d (%.1fs)", scene.id, scene.duration
    )

    client = get_elevenlabs_client()
    base_name = SCENE_FILE_PATTERN.format(scene.id)

    duration_ms = int(scene.duration * 1000)
    silence_ms = project.mix.scene_end_silence_ms or DEFAULT_SCENE_END_SILENCE_MS

    sfx_prompt = audio_prompt or DEFAULT_AUDIO_PROMPT
    sfx = _generate_sfx(sfx_prompt, scene.duration + 0.5, client)
    sfx = normalize_to_target(sfx, project.mix.normalize_target_db)

    sfx_path = audio_dir / f"{base_name}{SFX_SUFFIX}.wav"
    sfx.export(str(sfx_path), format="wav")
    logger.debug("Saved SFX: %s", sfx_path)

    sfx_trimmed = sfx[:duration_ms]
    sfx_trimmed = sfx_trimmed.fade_in(FADE_IN_MS).fade_out(FADE_OUT_MS)

    silence = AudioSegment.silent(duration=silence_ms)
    final = sfx_trimmed + silence

    base_path = audio_dir / f"{base_name}{BASE_SUFFIX}.wav"
    final.export(str(base_path), format="wav")
    logger.info("Saved base audio: %s (%d ms)", base_path, len(final))

    return len(final)


def generate_location_ambient(
    group: Group,
    location_id: str,
    duration_seconds: float,
    audio_dir: Path,
    project: Project,
) -> Path:
    logger.info("Generating ambient for location: %s", location_id)

    location = next((loc for loc in group.locations if loc.id == location_id), None)
    if not location or not location.ambient_prompt:
        msg = f"Location {location_id} has no ambient_prompt"
        raise ValueError(msg)

    client = get_elevenlabs_client()
    ambient_bytes = client.generate_sfx(
        prompt=f"{location.ambient_prompt}, loopable seamless",
        duration_seconds=MAX_SFX_DURATION_SECONDS,
    )
    ambient_chunk = _bytes_to_audio(ambient_bytes)
    ambient_chunk = normalize_to_target(ambient_chunk, project.mix.normalize_target_db)

    total_duration_ms = int((duration_seconds + AMBIENT_DURATION_BUFFER) * 1000)
    loops_needed = (total_duration_ms // len(ambient_chunk)) + 1
    ambient = ambient_chunk * loops_needed
    ambient = ambient[:total_duration_ms]

    filename = AMBIENT_FILENAME_PATTERN.format(location_id)
    ambient_path = audio_dir / filename
    ambient.export(str(ambient_path), format="wav")
    logger.info(
        "Saved ambient: %s (%d ms, looped %dx)",
        ambient_path,
        len(ambient),
        loops_needed,
    )

    return ambient_path


def generate_all_ambient(
    script_scenes: list[ScriptScene],
    group: Group,
    audio_dir: Path,
    project: Project,
) -> dict[str, Path]:
    unique_locations = {scene.location for scene in script_scenes}
    ambient_paths: dict[str, Path] = {}

    for location_id in unique_locations:
        location = next((loc for loc in group.locations if loc.id == location_id), None)
        if not location or not location.ambient_prompt:
            logger.debug("Skipping ambient for %s (no prompt)", location_id)
            continue

        ambient_file = audio_dir / AMBIENT_FILENAME_PATTERN.format(location_id)
        if ambient_file.exists():
            logger.debug("Ambient exists: %s", ambient_file)
            ambient_paths[location_id] = ambient_file
            continue

        total_duration = _calculate_location_duration(
            script_scenes, location_id, audio_dir
        )
        try:
            path = generate_location_ambient(
                group, location_id, total_duration, audio_dir, project
            )
            ambient_paths[location_id] = path
        except ValueError as e:
            logger.warning("Failed to generate ambient for %s: %s", location_id, e)

    return ambient_paths


def _calculate_location_duration(
    script_scenes: list[ScriptScene],
    location_id: str,
    audio_dir: Path,
) -> float:
    total_ms = 0
    for scene in script_scenes:
        if scene.location == location_id:
            base_path = (
                audio_dir / f"{SCENE_FILE_PATTERN.format(scene.id)}{BASE_SUFFIX}.wav"
            )
            if base_path.exists():
                total_ms += get_duration_ms(base_path)
    return total_ms / 1000.0


def generate_episode_music(
    group: Group,
    duration_seconds: float,
    audio_dir: Path,
    project: Project,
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
    music_chunk = normalize_to_target(music_chunk, project.mix.normalize_target_db)

    total_duration_ms = int((duration_seconds + MUSIC_DURATION_BUFFER) * 1000)
    loops_needed = (total_duration_ms // len(music_chunk)) + 1
    music = music_chunk * loops_needed
    music = music[:total_duration_ms]

    music_path = audio_dir / MUSIC_FILENAME
    music.export(str(music_path), format="wav")
    logger.info(
        "Saved music: %s (%d ms, looped %dx)", music_path, len(music), loops_needed
    )

    return music_path


def _mix_scene_with_layers(  # noqa: PLR0913
    scene_audio_path: Path,
    ambient_path: Path | None,
    ambient_offset_ms: int,
    music_path: Path | None,
    music_offset_ms: int,
    project: Project,
) -> AudioSegment:
    scene = AudioSegment.from_wav(str(scene_audio_path))
    target_length = len(scene)

    mixer = AudioMixer(
        ambient_volume_db=project.mix.ambient_volume_db,
        music_volume_db=project.mix.music_volume_db,
        normalize_target_db=project.mix.normalize_target_db,
    )

    if ambient_path and ambient_path.exists():
        full_ambient = normalize_to_target(
            AudioSegment.from_wav(str(ambient_path)), project.mix.normalize_target_db
        )
        ambient_len = len(full_ambient)
        if ambient_len > 0:
            wrapped_offset = ambient_offset_ms % ambient_len
            ambient = full_ambient[wrapped_offset : wrapped_offset + target_length]
            ambient = mixer.fit_to_length(ambient, target_length)
            ambient = ambient.fade_in(FADE_IN_MS).fade_out(FADE_OUT_MS)
            ambient = ambient + project.mix.ambient_volume_db
            scene = scene.overlay(ambient)

    if music_path and music_path.exists():
        full_music = normalize_to_target(
            AudioSegment.from_wav(str(music_path)), project.mix.normalize_target_db
        )
        music_len = len(full_music)
        if music_len > 0:
            wrapped_offset = music_offset_ms % music_len
            music = full_music[wrapped_offset : wrapped_offset + target_length]
            music = mixer.fit_to_length(music, target_length)
            music = music.fade_in(FADE_IN_MS).fade_out(FADE_OUT_MS)
            music = music + project.mix.music_volume_db
            scene = scene.overlay(music)

    mixed = normalize_to_target(scene, project.mix.mix_target_db)
    return limit_peaks(mixed, project.mix.max_peak_db)


def _calculate_total_duration(
    script_scenes: list[ScriptScene], audio_dir: Path
) -> float:
    total_ms = 0
    for scene in script_scenes:
        base_path = (
            audio_dir / f"{SCENE_FILE_PATTERN.format(scene.id)}{BASE_SUFFIX}.wav"
        )
        if base_path.exists():
            total_ms += get_duration_ms(base_path)
    return total_ms / 1000.0 + 10.0


def _apply_ambient_and_music_to_scenes(
    script_scenes: list[ScriptScene],
    audio_dir: Path,
    ambient_paths: dict[str, Path],
    music_path: Path | None,
    project: Project,
) -> None:
    logger.info(
        "Applying ambient (%d locations) and music to %d scenes",
        len(ambient_paths),
        len(script_scenes),
    )

    music_offset_ms = 0
    location_offsets: dict[str, int] = {}

    for scene in script_scenes:
        base_name = SCENE_FILE_PATTERN.format(scene.id)
        base_path = audio_dir / f"{base_name}{BASE_SUFFIX}.wav"
        final_path = audio_dir / f"{base_name}.wav"

        if not base_path.exists():
            continue

        ambient_path = ambient_paths.get(scene.location)
        ambient_offset = location_offsets.get(scene.location, 0)

        mixed = _mix_scene_with_layers(
            scene_audio_path=base_path,
            ambient_path=ambient_path,
            ambient_offset_ms=ambient_offset,
            music_path=music_path,
            music_offset_ms=music_offset_ms,
            project=project,
        )

        mixed.export(str(final_path), format="wav")
        music_offset_ms += len(mixed)
        location_offsets[scene.location] = ambient_offset + len(mixed)
        logger.debug("Applied layers to scene %d", scene.id)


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
        audio_prompt = _get_audio_prompt_from_visuals(
            scene.id, project_id, episode_num, script.title
        )
        if isinstance(scene, EffectScene):
            generate_effect_audio(scene, project, audio_dir, audio_prompt)
        else:
            ctx = SceneAudioContext(
                scene=scene,
                group=group,
                project=project,
                audio_dir=audio_dir,
                guests=guests,
                audio_prompt=audio_prompt,
            )
            generate_scene_audio(ctx)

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
        audio_prompt = _get_audio_prompt_from_visuals(
            scene.id, project_id, None, script.title
        )
        if isinstance(scene, EffectScene):
            generate_effect_audio(scene, project, audio_dir, audio_prompt)
        else:
            ctx = SceneAudioContext(
                scene=scene,
                group=group,
                project=project,
                audio_dir=audio_dir,
                audio_prompt=audio_prompt,
            )
            generate_scene_audio(ctx)

    logger.info("Audio generation complete: %d scenes", len(scenes))


def get_duration_ms(audio_path: Path) -> int:
    audio = AudioSegment.from_wav(str(audio_path))
    return len(audio)
