from __future__ import annotations

from pathlib import Path

FONT_DIR = Path(__file__).parent / "fonts"
DEFAULT_FONT = "CourierPrime-Regular.ttf"
BOLD_FONT = "CourierPrime-Bold.ttf"

FONT_SIZE = 48
NAME_FONT_SIZE = 40

FRAME_WIDTH = 1080
FRAME_HEIGHT = 1920

BOX_MARGIN_H_PERCENT = 0.08  # Safe zone for side buttons (like/share/etc)
BOX_MARGIN_BOTTOM_PERCENT = 0.12  # Safe zone for TikTok/Reels/Shorts controls
BOX_HEIGHT_PERCENT = 0.15
BOX_PADDING = 20
BOX_CORNER_RADIUS = 8

FADE_IN_DURATION = 0.15
FADE_OUT_DURATION = 0.20
HOLD_AFTER_SPEECH = 0.50
WORD_FADE_DURATION = 0.08

DEFAULT_BACKGROUND = "#1E1E1ECC"
DEFAULT_TEXT_COLOR = "#FFFFFF"
DEFAULT_NAME_COLOR = "#888888"

