from __future__ import annotations

import logging
from pathlib import Path

from pydub import AudioSegment

from cartoon_genai.audio.constants import (
    DEFAULT_AMBIENT_VOLUME_DB,
    DEFAULT_DIALOGUE_VOLUME_DB,
    DEFAULT_MUSIC_VOLUME_DB,
    DEFAULT_SFX_VOLUME_DB,
    DIALOGUE_TARGET_DB,
    FADE_IN_MS,
    FADE_OUT_MS,
    MAX_PEAK_DB,
    MIX_TARGET_DB,
    SFX_TARGET_DB,
)

DEFAULT_DIALOGUE_TARGET_DB = DIALOGUE_TARGET_DB
DEFAULT_SFX_TARGET_DB = SFX_TARGET_DB
DEFAULT_MIX_TARGET_DB = MIX_TARGET_DB
DEFAULT_MAX_PEAK_DB = MAX_PEAK_DB

logger = logging.getLogger(__name__)


def normalize_to_target(audio: AudioSegment, target_db: float) -> AudioSegment:
    if audio.dBFS == float("-inf"):
        return audio
    change = target_db - audio.dBFS
    return audio.apply_gain(change)


def limit_peaks(audio: AudioSegment, max_db: float = MAX_PEAK_DB) -> AudioSegment:
    if audio.max_dBFS > max_db:
        return audio.apply_gain(max_db - audio.max_dBFS)
    return audio


def load_audio(path: Path) -> AudioSegment:
    return AudioSegment.from_wav(str(path))


class AudioMixer:
    def __init__(  # noqa: PLR0913
        self,
        dialogue_volume_db: float = DEFAULT_DIALOGUE_VOLUME_DB,
        sfx_volume_db: float = DEFAULT_SFX_VOLUME_DB,
        ambient_volume_db: float = DEFAULT_AMBIENT_VOLUME_DB,
        music_volume_db: float = DEFAULT_MUSIC_VOLUME_DB,
        dialogue_target_db: float = DEFAULT_DIALOGUE_TARGET_DB,
        sfx_target_db: float = DEFAULT_SFX_TARGET_DB,
        mix_target_db: float = DEFAULT_MIX_TARGET_DB,
        max_peak_db: float = DEFAULT_MAX_PEAK_DB,
    ) -> None:
        self.dialogue_volume_db = dialogue_volume_db
        self.sfx_volume_db = sfx_volume_db
        self.ambient_volume_db = ambient_volume_db
        self.music_volume_db = music_volume_db
        self.dialogue_target_db = dialogue_target_db
        self.sfx_target_db = sfx_target_db
        self.mix_target_db = mix_target_db
        self.max_peak_db = max_peak_db

    def mix_scene(
        self,
        dialogue: AudioSegment,
        sfx: AudioSegment | None = None,
        ambient: AudioSegment | None = None,
        music: AudioSegment | None = None,
    ) -> AudioSegment:
        target_length = len(dialogue)

        dialogue_adj = normalize_to_target(dialogue, self.dialogue_target_db)
        dialogue_adj = dialogue_adj + self.dialogue_volume_db
        layers = [dialogue_adj]

        if sfx is not None:
            sfx_adj = normalize_to_target(sfx, self.sfx_target_db)
            sfx_adj = sfx_adj + self.sfx_volume_db
            sfx_adj = self.fit_to_length(sfx_adj, target_length)
            layers.append(sfx_adj)

        if ambient is not None:
            ambient_adj = normalize_to_target(ambient, self.sfx_target_db)
            ambient_adj = ambient_adj + self.ambient_volume_db
            ambient_adj = self.fit_to_length(ambient_adj, target_length)
            ambient_adj = ambient_adj.fade_in(FADE_IN_MS).fade_out(FADE_OUT_MS)
            layers.append(ambient_adj)

        if music is not None:
            music_adj = normalize_to_target(music, self.sfx_target_db)
            music_adj = music_adj + self.music_volume_db
            music_adj = self.fit_to_length(music_adj, target_length)
            music_adj = music_adj.fade_in(FADE_IN_MS).fade_out(FADE_OUT_MS)
            layers.append(music_adj)

        mixed = layers[0]
        for layer in layers[1:]:
            mixed = mixed.overlay(layer)

        mixed = normalize_to_target(mixed, self.mix_target_db)
        return limit_peaks(mixed, self.max_peak_db)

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
    dialogue = load_audio(dialogue_path)
    target_length = len(dialogue)

    sfx = None
    if sfx_path and sfx_path.exists():
        sfx = load_audio(sfx_path)

    ambient = None
    if ambient_path and ambient_path.exists():
        full_ambient = load_audio(ambient_path)
        ambient = full_ambient[ambient_offset_ms : ambient_offset_ms + target_length]

    music = None
    if music_path and music_path.exists():
        full_music = load_audio(music_path)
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
