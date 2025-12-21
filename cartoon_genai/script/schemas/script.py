from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

TransitionType = Literal["cut", "fade", "dissolve"]
BeatType = Literal["hook", "conflict", "complication", "decision", "ending"]
ModeType = Literal["serial", "standalone"]


class ScriptScene(BaseModel):
    id: int
    location: str
    character: str
    establishing_shot: bool = False
    text: str
    visual_prompt: str
    motion_prompt: str
    audio_prompt: str
    transition: TransitionType = "cut"


class Script(BaseModel):
    title: str
    group: str
    mode: ModeType
    episode_number: int | None = None
    previous_events: list[str] = []
    scenes: list[ScriptScene]
