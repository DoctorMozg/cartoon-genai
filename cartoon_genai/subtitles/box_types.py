from __future__ import annotations

import math
import random
from enum import Enum

from PIL import ImageDraw

HEX_WITH_ALPHA_LEN = 9
MIN_POLYGON_POINTS = 3
FULL_ALPHA = 255

# Drawing Constants for 4K resolution
STROKE_THIN = 8
STROKE_MEDIUM = 16
STROKE_THICK = 24

RADIUS_SMALL = 30
RADIUS_MEDIUM = 60
RADIUS_LARGE = 100

JAG_SIZE = 40
WAVE_SIZE = 30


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


def _get_faded_fill(fill: str, base_alpha: int, opacity: float) -> str:
    # fill is expected to be #RRGGBBAA
    # We take RGB from fill and apply base_alpha * opacity
    rgb = fill[:7]
    a = int(base_alpha * opacity)
    return f"{rgb}{a:02x}"


def _generate_jagged_points(
    x1: int, y1: int, x2: int, y2: int, jag_size: int = JAG_SIZE
) -> list[tuple[int, int]]:
    points = []
    # Use 2x jag_size step to ensure visible spikes
    step = jag_size * 2
    for x in range(x1, x2, step):
        offset = random.randint(-jag_size // 2, jag_size // 2)
        points.append((x, y1 + offset))
        points.append((x + jag_size, y1 - jag_size + offset))
    points.append((x2, y1))  # Corner

    for y in range(y1, y2, step):
        offset = random.randint(-jag_size // 2, jag_size // 2)
        points.append((x2 + offset, y))
        points.append((x2 + jag_size + offset, y + jag_size))
    points.append((x2, y2))  # Corner

    for x in range(x2, x1, -step):
        offset = random.randint(-jag_size // 2, jag_size // 2)
        points.append((x, y2 + offset))
        points.append((x - jag_size, y2 + jag_size + offset))
    points.append((x1, y2))  # Corner

    for y in range(y2, y1, -step):
        offset = random.randint(-jag_size // 2, jag_size // 2)
        points.append((x1 + offset, y))
        points.append((x1 - jag_size + offset, y - jag_size))
    points.append((x1, y1))  # Corner

    return points


def _generate_wavy_points(
    x1: int, y1: int, x2: int, y2: int, wave_size: int = WAVE_SIZE
) -> list[tuple[int, int]]:
    points = []
    step = wave_size * 2
    for x in range(x1, x2, step):
        offset = int(math.sin(x / step) * wave_size)
        points.append((x, y1 + offset))
    points.append((x2, y1))  # Corner

    for y in range(y1, y2, step):
        offset = int(math.sin(y / step) * wave_size)
        points.append((x2 + offset, y))
    points.append((x2, y2))  # Corner

    for x in range(x2, x1, -step):
        offset = int(math.sin(x / step) * wave_size)
        points.append((x, y2 + offset))
    points.append((x1, y2))  # Corner

    for y in range(y2, y1, -step):
        offset = int(math.sin(y / step) * wave_size)
        points.append((x1 + offset, y))
    points.append((x1, y1))  # Corner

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
        draw.rounded_rectangle(
            rect,
            radius=RADIUS_LARGE,
            fill=fill,
            outline=o("#000000", opacity),
            width=STROKE_MEDIUM,
        )

    elif box_type == BoxType.THOUGHT:
        draw.rounded_rectangle(
            rect,
            radius=RADIUS_MEDIUM,
            fill=fill,
            outline=o("#444444", opacity),
            width=STROKE_MEDIUM,
        )

    elif box_type == BoxType.WHISPER:
        draw.rounded_rectangle(
            rect,
            radius=RADIUS_SMALL,
            fill=fill,
            outline=o("#888888", opacity),
            width=STROKE_THIN,
        )

    elif box_type == BoxType.SHOUT:
        draw.rectangle(
            rect, fill=fill, outline=o("#000000", opacity), width=STROKE_THICK
        )

    elif box_type == BoxType.RADIO:
        draw.rectangle(
            rect, fill=fill, outline=o("#666666", opacity), width=STROKE_MEDIUM
        )

    elif box_type == BoxType.FLASHBACK:
        points = _generate_wavy_points(x1, y1, x2, y2, wave_size=WAVE_SIZE)
        if len(points) >= MIN_POLYGON_POINTS:
            draw.polygon(points, fill=fill)
            draw.line(
                [*points, points[0]],
                fill=o("#444444", opacity),
                width=STROKE_MEDIUM,
                joint="curve",
            )
        else:
            draw.rounded_rectangle(rect, radius=RADIUS_SMALL, fill=fill)

    elif box_type == BoxType.FEAR:
        random.seed(42)
        points = _generate_jagged_points(x1, y1, x2, y2, jag_size=JAG_SIZE)
        if len(points) >= MIN_POLYGON_POINTS:
            draw.polygon(points, fill=fill)
            draw.line(
                [*points, points[0]],
                fill=o("#222222", opacity),
                width=STROKE_MEDIUM,
                joint="curve",
            )
        else:
            draw.rectangle(rect, fill=fill)

    elif box_type == BoxType.COLD:
        draw.rectangle(
            rect, fill=fill, outline=o("#888888", opacity), width=STROKE_MEDIUM
        )

    elif box_type == BoxType.DRAMATIC:
        draw.rectangle(rect, outline=o("#000000", opacity), width=STROKE_MEDIUM)
        inner = (x1 + 40, y1 + 40, x2 - 40, y2 - 40)
        draw.rectangle(
            inner, fill=fill, outline=o("#000000", opacity), width=STROKE_THIN
        )

    elif box_type == BoxType.DYING:
        draw.rounded_rectangle(
            rect,
            radius=RADIUS_SMALL,
            fill=fill,
            outline=o("#AAAAAA", opacity),
            width=STROKE_THIN,
        )

    elif box_type == BoxType.SINISTER:
        draw.rectangle(
            rect, fill=fill, outline=o("#333333", opacity), width=STROKE_MEDIUM
        )

    elif box_type == BoxType.HAPPY:
        draw.rounded_rectangle(
            rect,
            radius=RADIUS_LARGE,
            fill=fill,
            outline=o("#999999", opacity),
            width=STROKE_MEDIUM,
        )

    elif box_type == BoxType.LOVE:
        draw.rounded_rectangle(
            rect,
            radius=RADIUS_LARGE,
            fill=fill,
            outline=o("#666666", opacity),
            width=STROKE_MEDIUM,
        )

    elif box_type == BoxType.EXCITED:
        draw.rounded_rectangle(
            rect,
            radius=RADIUS_MEDIUM,
            fill=fill,
            outline=o("#444444", opacity),
            width=STROKE_MEDIUM,
        )

    elif box_type == BoxType.SILLY:
        draw.rounded_rectangle(
            rect,
            radius=RADIUS_LARGE,
            fill=fill,
            outline=o("#777777", opacity),
            width=STROKE_MEDIUM,
        )

    elif box_type == BoxType.DREAM:
        draw.rounded_rectangle(
            rect,
            radius=RADIUS_LARGE,
            fill=fill,
            outline=o("#BBBBBB", opacity),
            width=STROKE_MEDIUM,
        )

    elif box_type == BoxType.MAGIC:
        draw.rounded_rectangle(
            rect,
            radius=RADIUS_MEDIUM,
            fill=fill,
            outline=o("#555555", opacity),
            width=STROKE_MEDIUM,
        )

    elif box_type == BoxType.VICTORY:
        draw.rectangle(
            rect, fill=fill, outline=o("#222222", opacity), width=STROKE_THICK
        )

    elif box_type == BoxType.EFFECT:
        random.seed(42)
        points = _generate_jagged_points(x1, y1, x2, y2, jag_size=JAG_SIZE)
        if len(points) >= MIN_POLYGON_POINTS:
            draw.polygon(points, fill=fill)
            draw.line(
                [*points, points[0]],
                fill=o("#000000", opacity),
                width=STROKE_THICK,
                joint="curve",
            )
        else:
            draw.rectangle(rect, fill=fill)

    else:
        pass
