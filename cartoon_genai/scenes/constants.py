from __future__ import annotations

SCENES_DIR = "scenes"
GUESTS_DIR = "guests"
SCENE_FILE_PATTERN = "scene_{:03d}.png"
GUEST_FILE_PATTERN = "{}.png"

# Leonardo 9:16 vertical (matches Wan2.2 aspect ratio, multiple of 8)
SCENE_WIDTH = 832
SCENE_HEIGHT = 1472

SCENE_NEGATIVE_PROMPT = "text, words, letters, watermark, signature, UI, frame"
GUEST_PROMPT_SUFFIX = "cinematic lighting, dramatic shadows, portrait"
GUEST_NEGATIVE_PROMPT = "background, scenery, environment, landscape, room"

TITLE_CARD_FILENAME = "title_card.png"
TITLE_CARD_NEGATIVE_PROMPT = "text, words, letters, UI, watermark, signature"
