from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, Field

TransitionType = Literal["cut", "fade", "dissolve"]
BeatType = Literal["hook", "conflict", "complication", "decision", "ending"]
ModeType = Literal["serial", "standalone"]
MotionType = Literal[
    "push_in", "pull_out", "pan_left", "pan_right", "drift", "bullet_time"
]
BoxType = Literal[
    "speech",
    "thought",
    "whisper",
    "shout",
    "radio",
    "flashback",
    "fear",
    "cold",
    "dramatic",
    "dying",
    "sinister",
    "happy",
    "love",
    "excited",
    "silly",
    "dream",
    "magic",
    "victory",
    "effect",
]


class BaseScene(BaseModel):
    id: int
    location: str
    surroundings: str = ""
    description: str = ""
    motion_type: MotionType = "drift"
    transition: TransitionType = "cut"


class DialogueScene(BaseScene):
    scene_type: Literal["dialogue"] = "dialogue"
    character: str
    text: str
    box_type: BoxType = "speech"


class EffectScene(BaseScene):
    scene_type: Literal["effect"] = "effect"
    text: str = ""
    duration: float = 1.5


class EstablishingScene(BaseScene):
    scene_type: Literal["establishing"] = "establishing"
    text: str = ""


ScriptScene = Annotated[
    DialogueScene | EffectScene | EstablishingScene,
    Field(discriminator="scene_type"),
]


class TitleCard(BaseModel):
    tagline: str
    description: str


class Script(BaseModel):
    title: str
    group: str
    mode: ModeType
    episode_number: int | None = None
    previous_events: list[str] = []
    title_card: TitleCard | None = None
    scenes: list[ScriptScene]
