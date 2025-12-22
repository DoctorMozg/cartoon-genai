from __future__ import annotations

SCENES_DIR = "scenes"
GUESTS_DIR = "guests"
SCENE_FILE_PATTERN = "scene_{:03d}.png"
GUEST_FILE_PATTERN = "{}.png"

# Leonardo standard vertical size (~9:16, multiple of 8)
SCENE_WIDTH = 832
SCENE_HEIGHT = 1216

SCENE_NEGATIVE_PROMPT = "text, words, letters, watermark, signature, UI, frame"
GUEST_PROMPT_SUFFIX = "cinematic lighting, dramatic shadows, portrait"
GUEST_NEGATIVE_PROMPT = "background, scenery, environment, landscape, room"
