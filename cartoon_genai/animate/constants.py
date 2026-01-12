from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cartoon_genai.cameraman.schemas import MotionType

CLIPS_DIR = "clips"
CLIP_FILE_PATTERN = "scene_{:03d}.mp4"

STATIC_SCENE_SUFFIX = (
    ", static frozen scene, still photograph, "
    "frozen moment in time, no subject movement, no object movement, "
    "everything is perfectly still except camera"
)

MOTION_PROMPTS: dict[MotionType, str] = {
    "push_in": "Slow dolly zoom in, camera pushes forward" + STATIC_SCENE_SUFFIX,
    "pull_out": "Slow dolly zoom out, camera pulls backward" + STATIC_SCENE_SUFFIX,
    "pan_left": "Smooth horizontal camera pan to the left" + STATIC_SCENE_SUFFIX,
    "pan_right": "Smooth horizontal camera pan to the right" + STATIC_SCENE_SUFFIX,
    "drift": "Slow camera drift with subtle parallax depth" + STATIC_SCENE_SUFFIX,
    "bullet_time": "Slow arc orbit around frozen subject" + STATIC_SCENE_SUFFIX,
}
DEFAULT_MOTION_TYPE: MotionType = "drift"

MOTION_NEGATIVE = (
    "motion, movement, animation, action, moving, walking, running, "
    "talking, speaking, lip movement, mouth moving, blinking, breathing, "
    "gesture, gesturing, waving, pointing, nodding, shaking, "
    "body movement, limb movement, arm movement, leg movement, "
    "hair movement, clothing movement, fabric movement, "
    "person appearing, person entering, person leaving, people appearing, "
    "object appearing, new elements, things appearing out of nowhere, "
    "vehicle movement, car driving, wheels turning, engine running, "
    "morphing, transforming, deformation, shape change, "
    "flowing, swaying, blowing, fluttering, waving, rippling, "
    "coming to life, awakening, animate, animated, "
    "camera equipment, camera lens, tripod, filming equipment"
)
