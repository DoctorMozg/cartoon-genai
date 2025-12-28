from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

TransitionType = Literal["cut", "fade", "dissolve"]
BeatType = Literal["hook", "conflict", "complication", "decision", "ending"]
MotionType = Literal[
    "push_in", "pull_out", "pan_left", "pan_right", "drift", "bullet_time"
]
SceneType = Literal["dialogue", "effect", "establishing"]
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
    scene_type: SceneType = Field(
        default="dialogue",
        description="dialogue/effect/establishing",
    )
    character: str = Field(
        default="narrator",
        description="Character ID or 'narrator'",
    )
    shot_type: ShotType = Field(
        default="medium_shot",
        description="Shot framing: close_up, medium_shot, wide_shot, or angles",
    )
    text: str = Field(
        default="",
        description="Dialogue 2-3 words, or effect name like 'CRUNCH'",
    )
    description: str = Field(
        description="Literary description: what happens, character intent, context"
    )
    visual_prompt: str = Field(description="Scene description for image generation")
    motion_type: MotionType = Field(
        default="drift",
        description="Camera motion: push_in, pull_out, pan, drift, bullet_time",
    )
    motion_prompt: str = Field(
        default="Subtle camera drift, still subject",
        description="Camera movement only, subjects must be static",
    )
    audio_prompt: str = Field(description="Action sounds only, not ambient")
    duration: float = Field(
        default=1.5,
        description="Duration in seconds (only for effect scenes, 1-2s)",
    )
    transition: TransitionType = Field(default="cut", description="Scene transition")
    beat: BeatType = Field(description="Story beat this scene represents")
    emotion: str = Field(description="Target emotion for this scene")
    box_type: BoxType = Field(
        default="speech",
        description="Caption box style (use 'speech' for dialogue, ignored for effect)",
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
    scenes: list[SceneSpec] = Field(description="List of scenes (20-30)")
