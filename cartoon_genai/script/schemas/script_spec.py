from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

TransitionType = Literal["cut", "fade", "dissolve"]
BeatType = Literal["hook", "conflict", "complication", "decision", "ending"]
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


class SceneSpec(BaseModel):
    id: int = Field(description="Scene number starting from 1")
    location: str = Field(description="Location ID from available locations")
    character: str = Field(description="Character ID or 'narrator'")
    establishing_shot: bool = Field(default=False, description="Location-only scene")
    shot_type: ShotType = Field(
        default="medium_shot",
        description="Shot framing: close_up, medium_shot, wide_shot, or angles",
    )
    text: str = Field(description="Dialogue or narration, max 15 words")
    visual_prompt: str = Field(description="Scene description for image generation")
    motion_type: MotionType = Field(
        default="drift",
        description="Camera motion: push_in, pull_out, pan_left, pan_right, drift",
    )
    motion_prompt: str = Field(
        default="Subtle camera drift, still subject",
        description="Camera movement only, subjects must be static",
    )
    audio_prompt: str = Field(description="Action sounds only, not ambient")
    transition: TransitionType = Field(default="cut", description="Scene transition")
    beat: BeatType = Field(description="Story beat this scene represents")
    emotion: str = Field(description="Target emotion for this scene")
    box_type: BoxType = Field(
        default="speech", description="Caption box style for emotional tone"
    )


class TitleCardSpec(BaseModel):
    visual_prompt: str = Field(
        description="Dramatic image for title card, NO text, evokes episode mood"
    )
    tagline: str = Field(description="Short catchy phrase, 3-7 words, for overlay")
    description: str = Field(
        description="Social media description, 1-2 sentences, hooks viewers"
    )


class ScriptSpec(BaseModel):
    title: str = Field(description="Episode title, punchy and intriguing")
    title_card: TitleCardSpec = Field(description="Title image and social media copy")
    scenes: list[SceneSpec] = Field(description="List of scenes (14-16)")
