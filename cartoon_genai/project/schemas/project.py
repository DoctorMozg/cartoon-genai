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


class Project(BaseModel):
    name: str
    group: str
    mode: Literal["serial", "standalone"]
    created_at: datetime = Field(default_factory=datetime.now)
    output: OutputSettings = Field(default_factory=OutputSettings)
    audio: AudioSettings = Field(default_factory=AudioSettings)
