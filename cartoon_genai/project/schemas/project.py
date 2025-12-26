from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

DEFAULT_RESOLUTION = "1080x1920"


class OutputSettings(BaseModel):
    resolution: str = DEFAULT_RESOLUTION
    fps: int = 30
    format: str = "mp4"


class AudioSettings(BaseModel):
    sample_rate: int = 44100
    channels: int = 2
    format: str = "wav"


class VoiceSettings(BaseModel):
    stability: float = Field(
        default=0.0, description="ElevenLabs v3: 0.0=Creative, 0.5=Natural, 1.0=Robust"
    )
    style: float = Field(default=0.8, description="0-1, higher = more emotional")


class MixSettings(BaseModel):
    scene_end_silence_ms: int = Field(default=800, description="Silence after scene")
    dialogue_volume_db: int = Field(default=0, description="Dialogue volume adjustment")
    music_volume_db: int = Field(default=-12, description="Background music volume")
    ambient_volume_db: int = Field(default=-8, description="Location ambient volume")
    sfx_volume_db: int = Field(default=-6, description="Action SFX volume")
    transition_duration: float = Field(default=0.5, description="Transition seconds")
    dialogue_target_db: float = Field(
        default=-18.0, description="Dialogue normalization"
    )
    sfx_target_db: float = Field(default=-20.0, description="SFX/ambient normalization")
    mix_target_db: float = Field(default=-14.0, description="Final mix normalization")
    max_peak_db: float = Field(default=-3.0, description="Peak limiter threshold")


class DiffusionSettings(BaseModel):
    draft_mode: bool = Field(default=False, description="Static image preview mode")
    quality_steps: int = Field(default=40, description="Inference steps")


class Project(BaseModel):
    name: str
    group: str
    mode: Literal["serial", "standalone"]
    created_at: datetime = Field(default_factory=datetime.now)
    output: OutputSettings = Field(default_factory=OutputSettings)
    audio: AudioSettings = Field(default_factory=AudioSettings)
    voice: VoiceSettings = Field(default_factory=VoiceSettings)
    mix: MixSettings = Field(default_factory=MixSettings)
    diffusion: DiffusionSettings = Field(default_factory=DiffusionSettings)
