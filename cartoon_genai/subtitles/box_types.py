from __future__ import annotations

import math
import random
from enum import Enum

from PIL import ImageDraw

HEX_WITH_ALPHA_LEN = 9
MIN_POLYGON_POINTS = 3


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
    border: str | None = None,
) -> None:
    x1, y1, x2, y2 = rect

    if box_type == BoxType.SPEECH:
        draw.rectangle(rect, fill=fill)

    elif box_type == BoxType.THOUGHT:
        draw.rounded_rectangle(rect, radius=12, fill=fill)

    elif box_type == BoxType.WHISPER:
        lighter_fill = (
            fill[:-2] + "60" if len(fill) == HEX_WITH_ALPHA_LEN else fill + "60"
        )
        draw.rounded_rectangle(
            rect, radius=4, fill=lighter_fill, outline=border, width=1
        )

    elif box_type == BoxType.SHOUT:
        draw.rectangle(rect, fill=fill, outline=border or "#FFFFFF", width=4)

    elif box_type == BoxType.RADIO:
        draw.rectangle(rect, fill=fill)
        for i in range(0, x2 - x1, 20):
            draw.line(
                [(x1 + i, y1), (x1 + i + 10, y1)], fill=border or "#888888", width=2
            )
            draw.line(
                [(x1 + i, y2), (x1 + i + 10, y2)], fill=border or "#888888", width=2
            )

    elif box_type == BoxType.FLASHBACK:
        sepia_fill = "#3D352880"
        points = _generate_wavy_points(x1, y1, x2, y2, wave_size=4)
        if len(points) >= MIN_POLYGON_POINTS:
            draw.polygon(points, fill=sepia_fill)
        else:
            draw.rounded_rectangle(rect, radius=8, fill=sepia_fill)

    elif box_type == BoxType.FEAR:
        random.seed(42)
        points = _generate_jagged_points(x1, y1, x2, y2, jag_size=6)
        if len(points) >= MIN_POLYGON_POINTS:
            draw.polygon(points, fill=fill)
        else:
            draw.rectangle(rect, fill=fill)

    elif box_type == BoxType.COLD:
        draw.rectangle(rect, fill=fill, outline="#88CCFF", width=2)

    elif box_type == BoxType.DRAMATIC:
        draw.rectangle(rect, outline=border or "#FFFFFF", width=3)
        inner = (x1 + 6, y1 + 6, x2 - 6, y2 - 6)
        draw.rectangle(inner, fill=fill, outline=border or "#FFFFFF", width=2)

    elif box_type == BoxType.DYING:
        faded_fill = (
            fill[:-2] + "66" if len(fill) == HEX_WITH_ALPHA_LEN else fill + "66"
        )
        draw.rounded_rectangle(rect, radius=4, fill=faded_fill)

    elif box_type == BoxType.SINISTER:
        dark_fill = "#1A0A0ACC"
        draw.rectangle(rect, fill=dark_fill, outline="#880000", width=2)

    elif box_type == BoxType.HAPPY:
        warm_fill = "#2A2A1ACC"
        draw.rounded_rectangle(rect, radius=16, fill=warm_fill)

    elif box_type == BoxType.LOVE:
        pink_fill = "#2A1A1ACC"
        draw.rounded_rectangle(
            rect, radius=16, fill=pink_fill, outline="#FF88AA", width=1
        )

    elif box_type == BoxType.EXCITED:
        bright_fill = "#1A2A1ACC"
        draw.rounded_rectangle(
            rect, radius=12, fill=bright_fill, outline="#88FF88", width=2
        )

    elif box_type == BoxType.SILLY:
        draw.rounded_rectangle(rect, radius=20, fill=fill)

    elif box_type == BoxType.DREAM:
        soft_fill = fill[:-2] + "88" if len(fill) == HEX_WITH_ALPHA_LEN else fill + "88"
        draw.rounded_rectangle(rect, radius=24, fill=soft_fill)

    elif box_type == BoxType.MAGIC:
        draw.rounded_rectangle(rect, radius=8, fill=fill, outline="#AA88FF", width=2)

    elif box_type == BoxType.VICTORY:
        draw.rectangle(rect, fill=fill, outline="#FFD700", width=3)

    else:  # BoxType.EFFECT - no box drawn for effect-only scenes
        pass
