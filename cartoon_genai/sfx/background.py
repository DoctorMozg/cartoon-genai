from __future__ import annotations

import io
import logging
from pathlib import Path

from PIL import Image

logger = logging.getLogger(__name__)

GREEN_MIN = 80
GREEN_DOMINANCE = 10
OLIVE_GREEN_MIN = 50
OLIVE_RED_MAX = 150
OLIVE_BLUE_MAX = 100
EDGE_SAMPLE_STEP = 2


def _is_greenscreen(pixel: tuple[int, ...]) -> bool:
    r, g, b = pixel[0], pixel[1], pixel[2]
    return g > GREEN_MIN and g > r + GREEN_DOMINANCE and g > b + GREEN_DOMINANCE


def _is_olive_green(pixel: tuple[int, ...]) -> bool:
    r, g, b = pixel[0], pixel[1], pixel[2]
    return (
        g > OLIVE_GREEN_MIN
        and g >= r
        and g > b
        and r < OLIVE_RED_MAX
        and b < OLIVE_BLUE_MAX
    )


def _is_background(pixel: tuple[int, ...]) -> bool:
    return _is_greenscreen(pixel) or _is_olive_green(pixel)


def _get_edge_seeds(width: int, height: int) -> list[tuple[int, int]]:
    seeds = []
    for x in range(0, width, EDGE_SAMPLE_STEP):
        seeds.append((x, 0))
        seeds.append((x, height - 1))
    for y in range(0, height, EDGE_SAMPLE_STEP):
        seeds.append((0, y))
        seeds.append((width - 1, y))
    return seeds


def _get_neighbors(x: int, y: int) -> list[tuple[int, int]]:
    return [
        (x + 1, y),
        (x - 1, y),
        (x, y + 1),
        (x, y - 1),
        (x + 1, y + 1),
        (x - 1, y - 1),
        (x + 1, y - 1),
        (x - 1, y + 1),
    ]


def remove_background_floodfill(image_path: Path) -> bytes:
    logger.info("Removing background via flood fill: %s", image_path.name)

    with Image.open(image_path) as original:
        img = original.convert("RGBA")
        pixels = img.load()
        width, height = img.size

        visited: set[tuple[int, int]] = set()
        to_make_transparent: set[tuple[int, int]] = set()

        seeds = _get_edge_seeds(width, height)
        stack = [s for s in seeds if s not in visited and _is_background(pixels[s])]

        while stack:
            x, y = stack.pop()

            if (x, y) in visited:
                continue
            if x < 0 or x >= width or y < 0 or y >= height:
                continue

            visited.add((x, y))
            pixel = pixels[x, y]

            if _is_background(pixel):
                to_make_transparent.add((x, y))
                for nx, ny in _get_neighbors(x, y):
                    if (nx, ny) not in visited:
                        stack.append((nx, ny))

        for x, y in to_make_transparent:
            pixels[x, y] = (0, 0, 0, 0)

        logger.info(
            "Made %d pixels transparent out of %d",
            len(to_make_transparent),
            width * height,
        )

        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        return buffer.getvalue()


def process_bubble_transparency(image_path: Path) -> Path:
    image_bytes = remove_background_floodfill(image_path)
    image_path.write_bytes(image_bytes)
    logger.info("Processed transparency: %s", image_path.name)
    return image_path
