from __future__ import annotations

CLIPS_DIR = "clips"
CLIP_FILE_PATTERN = "scene_{:03d}.mp4"

MOTION_PREFIX = (
    "Frozen moment photo coming to life. "
    "Camera movement only, subject completely still. "
    "No new elements, no people entering, no shape changes. "
    "Solid objects remain rigid. "
)
MOTION_SUFFIX = (
    " Maintain exact composition. "
    "No character movement. No object deformation. "
    "Very slow, subtle camera motion only."
)
DEFAULT_MOTION = "Gentle camera drift, frozen scene"
