from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

SfxStyle = Literal[
    "explosion",
    "impact",
    "whoosh",
    "scream",
    "whisper",
    "electric",
    "splash",
    "crack",
    "thud",
    "creak",
    "ambient",
]

SfxPosition = Literal[
    "center",
    "top_left",
    "top_center",
    "top_right",
    "bottom_left",
    "bottom_center",
    "bottom_right",
]

SfxSize = Literal["small", "medium", "large"]


class SoundEffect(BaseModel):
    id: str
    prompt: str
    style: SfxStyle = Field(default="impact")
    duration: float = Field(default=5.0)
    audio_file: str | None = None
    bubble_file: str | None = None


class BubbleStyle(BaseModel):
    style_image: str | None = None
    art_direction: str = Field(
        default="Comic book style, bold outlined letters, dynamic angles"
    )


class SfxLibrary(BaseModel):
    id: str
    name: str
    style_prefix: str = Field(
        default="",
        description="Style prefix added to all audio effect prompts",
    )
    bubble_style: BubbleStyle = Field(default_factory=BubbleStyle)
    effects: list[SoundEffect] = Field(default_factory=list)
