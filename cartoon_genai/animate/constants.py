from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cartoon_genai.cameraman.schemas import MotionType

CLIPS_DIR = "clips"
CLIP_FILE_PATTERN = "scene_{:03d}.mp4"

MOTION_PROMPTS: dict[MotionType, str] = {
    "push_in": "Camera pushes forward toward subject",
    "pull_out": "Camera pulls backward revealing scene",
    "pan_left": "Camera pans smoothly to the left",
    "pan_right": "Camera pans smoothly to the right",
    "drift": "Camera drifts with parallax motion",
    "bullet_time": "Slow arc around frozen subject",
}
DEFAULT_MOTION_TYPE: MotionType = "drift"

MOTION_NEGATIVE = (
    "walking, running, moving, driving, animation, motion, "
    "people entering, people leaving, new elements appearing, "
    "vehicle movement, car driving, wheels turning, "
    "character animation, body movement, changing pose, "
    "morphing, deformation, flowing, swaying, blowing, "
    "coming to life, awakening, "
    "camera, camera equipment, camera lens, tripod, filming equipment, "
    "video camera, movie camera, physical camera"
)
