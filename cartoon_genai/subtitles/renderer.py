from __future__ import annotations

from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from cartoon_genai.subtitles.box_types import BoxType, draw_box
from cartoon_genai.subtitles.constants import (
    BOLD_FONT,
    BOX_MARGIN_BOTTOM_PERCENT,
    BOX_MARGIN_H_PERCENT,
    BOX_PADDING,
    DEFAULT_BACKGROUND,
    DEFAULT_FONT,
    DEFAULT_NAME_COLOR,
    DEFAULT_TEXT_COLOR,
    EFFECT_FONT,
    EFFECT_FONT_SIZE,
    FONT_DIR,
    FONT_SIZE,
    FRAME_HEIGHT,
    FRAME_WIDTH,
    LINE_SPACING,
    NAME_FONT_SIZE,
    NAME_LINE_SPACING,
)

HEX_RGB_LEN = 6
HEX_RGBA_LEN = 8
SUPERSAMPLE_SCALE = 1


def _hex_to_rgba(hex_color: str) -> tuple[int, int, int, int]:
    hex_color = hex_color.lstrip("#")
    if len(hex_color) == HEX_RGB_LEN:
        r, g, b = (
            int(hex_color[0:2], 16),
            int(hex_color[2:4], 16),
            int(hex_color[4:6], 16),
        )
        return (r, g, b, 255)
    if len(hex_color) == HEX_RGBA_LEN:
        r, g, b = (
            int(hex_color[0:2], 16),
            int(hex_color[2:4], 16),
            int(hex_color[4:6], 16),
        )
        a = int(hex_color[6:8], 16)
        return (r, g, b, a)
    return (255, 255, 255, 255)


@lru_cache(maxsize=32)
def _load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    font_path = FONT_DIR / name
    if font_path.exists():
        return ImageFont.truetype(str(font_path), size)
    return ImageFont.load_default()


def _apply_opacity(color: tuple[int, int, int, int], opacity: float) -> tuple[int, ...]:
    r, g, b, a = color
    return (r, g, b, int(a * opacity))


def _wrap_words_with_indices(
    words: list[str], font: ImageFont.FreeTypeFont, max_width: int
) -> list[list[int]]:
    lines: list[list[int]] = []
    current_line: list[int] = []
    current_text: list[str] = []

    for i, word in enumerate(words):
        test_line = " ".join([*current_text, word])
        bbox = font.getbbox(test_line)
        width = bbox[2] - bbox[0]
        if width <= max_width:
            current_line.append(i)
            current_text.append(word)
        else:
            if current_line:
                lines.append(current_line)
            current_line = [i]
            current_text = [word]

    if current_line:
        lines.append(current_line)

    return lines


def _line_width(word: str, font: ImageFont.FreeTypeFont) -> int:
    left, _top, right, _bottom = font.getbbox(word)
    return int(right - left)


def _line_width_with_space(word: str, font: ImageFont.FreeTypeFont) -> int:
    left, _top, right, _bottom = font.getbbox(word + " ")
    return int(right - left)


def _measure_lines(
    words: list[str],
    font: ImageFont.FreeTypeFont,
    max_width: int,
) -> tuple[list[list[int]], list[int], int]:
    line_indices = _wrap_words_with_indices(words, font, max_width)
    line_widths: list[int] = []
    max_line_width = 0

    for indices in line_indices:
        width = 0
        for idx in indices:
            width += _line_width_with_space(words[idx], font)

        if indices:
            last = words[indices[-1]]
            width -= _line_width_with_space(last, font) - _line_width(last, font)

        line_widths.append(width)
        max_line_width = max(max_line_width, width)

    return line_indices, line_widths, max_line_width


def _name_metrics(character_name: str, scale: int) -> tuple[int, int]:
    name_font = _load_font(BOLD_FONT, NAME_FONT_SIZE * scale)
    bbox = name_font.getbbox(character_name.upper())
    name_width = bbox[2] - bbox[0]
    name_height = (NAME_FONT_SIZE + NAME_LINE_SPACING) * scale
    return name_width, name_height


def get_box_layout(
    words: list[str],
    character_name: str | None = None,
) -> tuple[int, int]:
    s = SUPERSAMPLE_SCALE
    margin_h = int(FRAME_WIDTH * s * BOX_MARGIN_H_PERCENT)
    padding = BOX_PADDING * s
    max_width_allowed = FRAME_WIDTH * s - (2 * margin_h) - (2 * padding)
    text_font = _load_font(DEFAULT_FONT, FONT_SIZE * s)

    name_width = 0
    name_height_val = 0
    if character_name:
        name_width, name_height_val = _name_metrics(character_name, s)

    line_indices, _, max_line_width = _measure_lines(
        words,
        text_font,
        max_width_allowed,
    )

    content_width = max(max_line_width, name_width)
    box_width = content_width + (padding * 2)

    num_lines = len(line_indices)
    sample_bbox = text_font.getbbox("Ag")
    actual_line_height = sample_bbox[3] - sample_bbox[1]
    text_height = (
        num_lines * actual_line_height + max(0, num_lines - 1) * LINE_SPACING * s
    )
    total_box_height = name_height_val + text_height + (padding * 2)

    return box_width, int(total_box_height)


def render_caption_frame(  # noqa: PLR0913, PLR0915
    words: list[str],
    word_opacities: list[float],
    box_type: BoxType,
    character_name: str | None = None,
    box_opacity: float = 1.0,
    override_width: int | None = None,
    override_height: int | None = None,
) -> Image.Image:
    s = SUPERSAMPLE_SCALE
    frame = Image.new("RGBA", (FRAME_WIDTH * s, FRAME_HEIGHT * s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(frame, mode="RGBA")

    margin_h = int(FRAME_WIDTH * s * BOX_MARGIN_H_PERCENT)
    margin_bottom = int(FRAME_HEIGHT * s * BOX_MARGIN_BOTTOM_PERCENT)
    padding = BOX_PADDING * s

    max_width_allowed = FRAME_WIDTH * s - (2 * margin_h) - (2 * padding)
    text_font = _load_font(DEFAULT_FONT, FONT_SIZE * s)

    line_indices, line_widths, max_line_width = _measure_lines(
        words, text_font, max_width_allowed
    )

    name_width = 0
    name_height_val = 0
    if character_name:
        name_width, name_height_val = _name_metrics(character_name, s)

    content_width = max(max_line_width, name_width)
    natural_width = content_width + (padding * 2)

    text_height = (
        (n := len(line_indices)) * FONT_SIZE + max(0, n - 1) * LINE_SPACING
    ) * s
    natural_height = name_height_val + text_height + (padding * 2)

    box_width = override_width if override_width is not None else int(natural_width)
    total_box_height = (
        override_height if override_height is not None else int(natural_height)
    )

    # Center box horizontally
    box_x1 = int((FRAME_WIDTH * s - box_width) // 2)
    box_x2 = int(box_x1 + box_width)

    # Calculate height position
    box_y2 = int(FRAME_HEIGHT * s - margin_bottom)
    box_y1 = int(box_y2 - total_box_height)

    # Ignore individual style for now and use defaults
    bg_color = _hex_to_rgba(DEFAULT_BACKGROUND)

    # Apply standard fade in/out opacity logic
    bg_with_opacity = _apply_opacity(bg_color, box_opacity)
    r, g, b, a = bg_with_opacity
    fill_hex = f"#{r:02x}{g:02x}{b:02x}{a:02x}"
    draw_box(draw, (box_x1, box_y1, box_x2, box_y2), box_type, fill_hex, box_opacity)

    center_x = box_x1 + (box_width // 2)
    box_center_y = (box_y1 + box_y2) // 2

    sample_bbox = text_font.getbbox("Ag")
    actual_line_height = sample_bbox[3] - sample_bbox[1]

    num_lines = len(line_indices)
    actual_text_height = (
        num_lines * actual_line_height + max(0, num_lines - 1) * LINE_SPACING * s
    )
    content_height = name_height_val + actual_text_height
    current_y = box_center_y - (content_height // 2)

    if character_name:
        name_x = center_x - (name_width // 2)
        name_font = _load_font(BOLD_FONT, NAME_FONT_SIZE * s)
        name_color = _hex_to_rgba(DEFAULT_NAME_COLOR)
        name_with_opacity = _apply_opacity(name_color, box_opacity)

        draw.text(
            (name_x, current_y),
            character_name.upper(),
            font=name_font,
            fill=name_with_opacity,
            stroke_width=s,
            stroke_fill=(0, 0, 0, int(128 * box_opacity)),
            anchor="lt",
        )
        current_y += name_height_val

    text_color = _hex_to_rgba(DEFAULT_TEXT_COLOR)

    for i, indices in enumerate(line_indices):
        line_width = line_widths[i]
        current_x = center_x - (line_width // 2)

        for idx in indices:
            word = words[idx]
            opacity = word_opacities[idx] * box_opacity
            if opacity > 0:
                color = _apply_opacity(text_color, opacity)
                draw.text(
                    (current_x, current_y),
                    word,
                    font=text_font,
                    fill=color,
                    anchor="lt",
                )
            current_x += _line_width_with_space(word, text_font)
        current_y += actual_line_height + (
            0 if i == len(line_indices) - 1 else LINE_SPACING * s
        )

    if s == 1:
        return frame
    return frame.resize((FRAME_WIDTH, FRAME_HEIGHT), Image.Resampling.LANCZOS)


def render_effect_frame(
    text: str,
    opacity: float = 1.0,
) -> Image.Image:
    s = SUPERSAMPLE_SCALE
    frame = Image.new("RGBA", (FRAME_WIDTH * s, FRAME_HEIGHT * s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(frame, mode="RGBA")

    font = _load_font(EFFECT_FONT, EFFECT_FONT_SIZE * s)
    bbox = font.getbbox(text)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    padding = BOX_PADDING * s
    box_width = text_width + padding * 2
    box_height = text_height + padding * 2

    box_x1 = (FRAME_WIDTH * s - box_width) // 2
    box_y1 = (FRAME_HEIGHT * s - box_height) // 2
    box_x2 = box_x1 + box_width
    box_y2 = box_y1 + box_height

    bg_color = _hex_to_rgba(DEFAULT_BACKGROUND)
    bg_with_opacity = _apply_opacity(bg_color, opacity)
    r, g, b, a = bg_with_opacity
    fill_hex = f"#{r:02x}{g:02x}{b:02x}{a:02x}"

    draw_box(draw, (box_x1, box_y1, box_x2, box_y2), BoxType.EFFECT, fill_hex, opacity)

    center_x = FRAME_WIDTH * s // 2
    center_y = FRAME_HEIGHT * s // 2

    text_color = _hex_to_rgba(DEFAULT_TEXT_COLOR)
    color_with_opacity = _apply_opacity(text_color, opacity)
    draw.text(
        (center_x, center_y),
        text,
        font=font,
        fill=color_with_opacity,
        anchor="mm",
        stroke_width=3 * s,
        stroke_fill=(0, 0, 0, int(200 * opacity)),
    )

    if s == 1:
        return frame
    return frame.resize((FRAME_WIDTH, FRAME_HEIGHT), Image.Resampling.LANCZOS)
