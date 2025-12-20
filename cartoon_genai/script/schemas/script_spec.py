from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

TransitionType = Literal["cut", "fade", "dissolve"]
BeatType = Literal["hook", "conflict", "complication", "decision", "ending"]


class SceneSpec(BaseModel):
    id: int = Field(description="Scene number starting from 1")
    location: str = Field(description="Location ID from available locations")
    character: str = Field(description="Character ID or 'narrator'")
    text: str = Field(description="Dialogue or narration, max 15 words")
    visual_prompt: str = Field(description="Scene description for image generation")
    motion_prompt: str = Field(description="Camera and character movement")
    audio_prompt: str = Field(description="Ambient sounds and SFX")
    transition: TransitionType = Field(default="cut", description="Scene transition")
    beat: BeatType = Field(description="Story beat this scene represents")
    emotion: str = Field(description="Target emotion for this scene")


class ScriptSpec(BaseModel):
    title: str = Field(description="Episode title")
    scenes: list[SceneSpec] = Field(description="List of scenes (6-10)")

