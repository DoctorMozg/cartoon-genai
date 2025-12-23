from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

TransitionType = Literal["cut", "fade", "dissolve"]
BeatType = Literal["hook", "conflict", "complication", "decision", "ending"]
ModeType = Literal["serial", "standalone"]
MotionType = Literal["push_in", "pull_out", "pan_left", "pan_right", "drift"]
ShotType = Literal[
    "close_up",
    "medium_shot",
    "wide_shot",
    "extreme_close_up",
    "low_angle",
    "high_angle",
    "dutch_angle",
    "bird_eye",
    "worm_eye",
    "over_shoulder",
    "silhouette",
    "pov",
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
]


class ScriptScene(BaseModel):
    id: int
    location: str
    character: str
    establishing_shot: bool = False
    shot_type: ShotType = "medium_shot"
    text: str
    visual_prompt: str
    motion_type: MotionType = "drift"
    motion_prompt: str = ""
    audio_prompt: str
    transition: TransitionType = "cut"
    box_type: BoxType = "speech"


class TitleCard(BaseModel):
    visual_prompt: str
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
