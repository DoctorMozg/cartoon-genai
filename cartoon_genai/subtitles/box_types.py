from __future__ import annotations

import math
import random
from enum import Enum

from PIL import ImageDraw

HEX_WITH_ALPHA_LEN = 9
MIN_POLYGON_POINTS = 3
FULL_ALPHA = 255


class BoxType(str, Enum):
    SPEECH = "speech"
    THOUGHT = "thought"
    WHISPER = "whisper"
    SHOUT = "shout"
    RADIO = "radio"
    FLASHBACK = "flashback"
    FEAR = "fear"
    COLD = "cold"
    DRAMATIC = "dramatic"
    DYING = "dying"
    SINISTER = "sinister"
    HAPPY = "happy"
    LOVE = "love"
    EXCITED = "excited"
    SILLY = "silly"
    DREAM = "dream"
    MAGIC = "magic"
    VICTORY = "victory"
    EFFECT = "effect"


def _apply_opacity_to_hex(color: str, opacity: float) -> str:
    color = color.lstrip("#")
    r = int(color[0:2], 16)
    g = int(color[2:4], 16)
    b = int(color[4:6], 16)
    a = int(FULL_ALPHA * opacity)
    return f"#{r:02x}{g:02x}{b:02x}{a:02x}"


def _generate_jagged_points(
    x1: int, y1: int, x2: int, y2: int, jag_size: int = 8
) -> list[tuple[int, int]]:
    points = []
    for x in range(x1, x2, jag_size * 2):
        offset = random.randint(-jag_size // 2, jag_size // 2)
        points.append((x, y1 + offset))
        points.append((x + jag_size, y1 - jag_size + offset))
    for y in range(y1, y2, jag_size * 2):
        offset = random.randint(-jag_size // 2, jag_size // 2)
        points.append((x2 + offset, y))
        points.append((x2 + jag_size + offset, y + jag_size))
    for x in range(x2, x1, -jag_size * 2):
        offset = random.randint(-jag_size // 2, jag_size // 2)
        points.append((x, y2 + offset))
        points.append((x - jag_size, y2 + jag_size + offset))
    for y in range(y2, y1, -jag_size * 2):
        offset = random.randint(-jag_size // 2, jag_size // 2)
        points.append((x1 + offset, y))
        points.append((x1 - jag_size + offset, y - jag_size))
    return points


def _generate_wavy_points(
    x1: int, y1: int, x2: int, y2: int, wave_size: int = 6
) -> list[tuple[int, int]]:
    points = []
    step = wave_size * 2
    for x in range(x1, x2, step):
        offset = int(math.sin(x / step) * wave_size)
        points.append((x, y1 + offset))
    for y in range(y1, y2, step):
        offset = int(math.sin(y / step) * wave_size)
        points.append((x2 + offset, y))
    for x in range(x2, x1, -step):
        offset = int(math.sin(x / step) * wave_size)
        points.append((x, y2 + offset))
    for y in range(y2, y1, -step):
        offset = int(math.sin(y / step) * wave_size)
        points.append((x1 + offset, y))
    return points


def draw_box(  # noqa: C901, PLR0912, PLR0915
    draw: ImageDraw.ImageDraw,
    rect: tuple[int, int, int, int],
    box_type: BoxType,
    fill: str,
    opacity: float = 1.0,
) -> None:
    x1, y1, x2, y2 = rect
    o = _apply_opacity_to_hex

    if box_type == BoxType.SPEECH:
        draw.rectangle(rect, fill=fill)

    elif box_type == BoxType.THOUGHT:
        draw.rounded_rectangle(
            rect, radius=20, fill=fill, outline=o("#AAAAAA", opacity), width=3
        )

    elif box_type == BoxType.WHISPER:
        lighter_fill = (
            fill[:-2] + "50" if len(fill) == HEX_WITH_ALPHA_LEN else fill + "50"
        )
        draw.rounded_rectangle(
            rect, radius=6, fill=lighter_fill, outline=o("#666666", opacity), width=2
        )

    elif box_type == BoxType.SHOUT:
        draw.rectangle(rect, fill=fill, outline=o("#FFFFFF", opacity), width=6)

    elif box_type == BoxType.RADIO:
        draw.rectangle(rect, fill=fill, outline=o("#FFAA00", opacity), width=4)

    elif box_type == BoxType.FLASHBACK:
        points = _generate_wavy_points(x1, y1, x2, y2, wave_size=6)
        if len(points) >= MIN_POLYGON_POINTS:
            draw.polygon(points, fill=fill, outline=o("#888888", opacity))
        else:
            draw.rounded_rectangle(rect, radius=8, fill=fill)

    elif box_type == BoxType.FEAR:
        random.seed(42)
        points = _generate_jagged_points(x1, y1, x2, y2, jag_size=10)
        if len(points) >= MIN_POLYGON_POINTS:
            draw.polygon(points, fill=fill, outline=o("#FF0000", opacity))
        else:
            draw.rectangle(rect, fill=fill)

    elif box_type == BoxType.COLD:
        draw.rectangle(rect, fill=fill, outline=o("#00CCFF", opacity), width=5)

    elif box_type == BoxType.DRAMATIC:
        draw.rectangle(rect, outline=o("#FFFFFF", opacity), width=5)
        inner = (x1 + 10, y1 + 10, x2 - 10, y2 - 10)
        draw.rectangle(inner, fill=fill, outline=o("#FFFFFF", opacity), width=3)

    elif box_type == BoxType.DYING:
        faded_fill = (
            fill[:-2] + "55" if len(fill) == HEX_WITH_ALPHA_LEN else fill + "55"
        )
        draw.rounded_rectangle(
            rect, radius=6, fill=faded_fill, outline=o("#444444", opacity), width=2
        )

    elif box_type == BoxType.SINISTER:
        draw.rectangle(rect, fill=fill, outline=o("#CC0000", opacity), width=5)

    elif box_type == BoxType.HAPPY:
        draw.rounded_rectangle(
            rect, radius=24, fill=fill, outline=o("#FFDD00", opacity), width=4
        )

    elif box_type == BoxType.LOVE:
        draw.rounded_rectangle(
            rect, radius=24, fill=fill, outline=o("#FF4488", opacity), width=5
        )

    elif box_type == BoxType.EXCITED:
        draw.rounded_rectangle(
            rect, radius=16, fill=fill, outline=o("#00FF00", opacity), width=5
        )

    elif box_type == BoxType.SILLY:
        draw.rounded_rectangle(
            rect, radius=30, fill=fill, outline=o("#FF00FF", opacity), width=4
        )

    elif box_type == BoxType.DREAM:
        soft_fill = fill[:-2] + "70" if len(fill) == HEX_WITH_ALPHA_LEN else fill + "70"
        draw.rounded_rectangle(
            rect, radius=30, fill=soft_fill, outline=o("#8888FF", opacity), width=4
        )

    elif box_type == BoxType.MAGIC:
        draw.rounded_rectangle(
            rect, radius=12, fill=fill, outline=o("#BB44FF", opacity), width=5
        )

    elif box_type == BoxType.VICTORY:
        draw.rectangle(rect, fill=fill, outline=o("#FFD700", opacity), width=6)

    else:  # BoxType.EFFECT - no box drawn for effect-only scenes
        pass
