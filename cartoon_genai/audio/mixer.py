from __future__ import annotations

import logging
from pathlib import Path

from pydub import AudioSegment

from cartoon_genai.audio.constants import (
    DEFAULT_AMBIENT_VOLUME_DB,
    DEFAULT_DIALOGUE_VOLUME_DB,
    DEFAULT_MUSIC_VOLUME_DB,
    DEFAULT_SFX_VOLUME_DB,
    FADE_IN_MS,
    FADE_OUT_MS,
)

logger = logging.getLogger(__name__)

TARGET_LUFS = -16.0
HEADROOM_DB = -1.0


def normalize_audio(
    audio: AudioSegment, target_db: float = HEADROOM_DB
) -> AudioSegment:
    change = target_db - audio.dBFS
    return audio.apply_gain(change)


def load_and_normalize(path: Path) -> AudioSegment:
    audio = AudioSegment.from_wav(str(path))
    return normalize_audio(audio)


class AudioMixer:
    def __init__(
        self,
        dialogue_volume_db: float = DEFAULT_DIALOGUE_VOLUME_DB,
        sfx_volume_db: float = DEFAULT_SFX_VOLUME_DB,
        ambient_volume_db: float = DEFAULT_AMBIENT_VOLUME_DB,
        music_volume_db: float = DEFAULT_MUSIC_VOLUME_DB,
    ) -> None:
        self.dialogue_volume_db = dialogue_volume_db
        self.sfx_volume_db = sfx_volume_db
        self.ambient_volume_db = ambient_volume_db
        self.music_volume_db = music_volume_db

    def mix_scene(
        self,
        dialogue: AudioSegment,
        sfx: AudioSegment | None = None,
        ambient: AudioSegment | None = None,
        music: AudioSegment | None = None,
    ) -> AudioSegment:
        target_length = len(dialogue)

        dialogue_norm = normalize_audio(dialogue)
        dialogue_adj = dialogue_norm + self.dialogue_volume_db

        layers = [dialogue_adj]

        if sfx is not None:
            sfx_norm = normalize_audio(sfx)
            sfx_adj = sfx_norm + self.sfx_volume_db
            sfx_adj = self.fit_to_length(sfx_adj, target_length)
            layers.append(sfx_adj)

        if ambient is not None:
            ambient_norm = normalize_audio(ambient)
            ambient_adj = ambient_norm + self.ambient_volume_db
            ambient_adj = self.fit_to_length(ambient_adj, target_length)
            ambient_adj = ambient_adj.fade_in(FADE_IN_MS).fade_out(FADE_OUT_MS)
            layers.append(ambient_adj)

        if music is not None:
            music_norm = normalize_audio(music)
            music_adj = music_norm + self.music_volume_db
            music_adj = self.fit_to_length(music_adj, target_length)
            music_adj = music_adj.fade_in(FADE_IN_MS).fade_out(FADE_OUT_MS)
            layers.append(music_adj)

        mixed = layers[0]
        for layer in layers[1:]:
            mixed = mixed.overlay(layer)

        return normalize_audio(mixed, target_db=HEADROOM_DB)

    def fit_to_length(self, audio: AudioSegment, target_ms: int) -> AudioSegment:
        if len(audio) >= target_ms:
            return audio[:target_ms]

        loops = (target_ms // len(audio)) + 1
        extended = audio * loops
        return extended[:target_ms]


def mix_layers_for_scene(  # noqa: PLR0913
    dialogue_path: Path,
    sfx_path: Path | None = None,
    ambient_path: Path | None = None,
    music_path: Path | None = None,
    ambient_offset_ms: int = 0,
    music_offset_ms: int = 0,
    dialogue_volume_db: float = DEFAULT_DIALOGUE_VOLUME_DB,
    sfx_volume_db: float = DEFAULT_SFX_VOLUME_DB,
    ambient_volume_db: float = DEFAULT_AMBIENT_VOLUME_DB,
    music_volume_db: float = DEFAULT_MUSIC_VOLUME_DB,
) -> AudioSegment:
    dialogue = load_and_normalize(dialogue_path)
    target_length = len(dialogue)

    sfx = None
    if sfx_path and sfx_path.exists():
        sfx = load_and_normalize(sfx_path)

    ambient = None
    if ambient_path and ambient_path.exists():
        full_ambient = load_and_normalize(ambient_path)
        ambient = full_ambient[ambient_offset_ms : ambient_offset_ms + target_length]

    music = None
    if music_path and music_path.exists():
        full_music = load_and_normalize(music_path)
        music = full_music[music_offset_ms : music_offset_ms + target_length]

    mixer = AudioMixer(
        dialogue_volume_db=dialogue_volume_db,
        sfx_volume_db=sfx_volume_db,
        ambient_volume_db=ambient_volume_db,
        music_volume_db=music_volume_db,
    )

    return mixer.mix_scene(
        dialogue=dialogue,
        sfx=sfx,
        ambient=ambient,
        music=music,
    )
