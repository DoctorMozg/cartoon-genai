from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

ShotType = Literal[
    "close_up",
    "medium_shot",
    "wide_shot",
    "extreme_wide_shot",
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
MotionType = Literal[
    "push_in", "pull_out", "pan_left", "pan_right", "drift", "bullet_time"
]
TransitionType = Literal["cut", "fade", "dissolve"]


class SceneVisuals(BaseModel):
    scene_id: int
    visual_prompt: str
    shot_type: ShotType = "medium_shot"
    motion_type: MotionType = "drift"
    transition: TransitionType = "cut"
    use_char_ref: bool = False
    char_ref_id: str | None = None
    char_ref_power: float = 0.55
    style_weight: float = 0.35
    audio_prompt: str = ""
    image_description: str = ""
    scene_brief: str = ""


class TitleCardVisuals(BaseModel):
    visual_prompt: str


class EpisodeVisuals(BaseModel):
    episode_number: int | None = None
    title_card: TitleCardVisuals | None = None
    scenes: list[SceneVisuals]
