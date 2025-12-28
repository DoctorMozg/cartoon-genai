from __future__ import annotations

from PIL import Image, ImageDraw, ImageFont

from cartoon_genai.groups.schemas.group import SubtitleStyle
from cartoon_genai.subtitles.box_types import BoxType, draw_box
from cartoon_genai.subtitles.constants import (
    BOLD_FONT,
    BOX_MARGIN_BOTTOM_PERCENT,
    BOX_MARGIN_H_PERCENT,
    BOX_PADDING,
    DEFAULT_FONT,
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
SUPERSAMPLE_SCALE = 4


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


def _load_font(name: str, size: int) -> ImageFont.FreeTypeFont:
    font_path = FONT_DIR / name
    if font_path.exists():
        return ImageFont.truetype(str(font_path), size)
    return ImageFont.load_default()


def _apply_opacity(color: tuple[int, int, int, int], opacity: float) -> tuple[int, ...]:
    r, g, b, a = color
    return (r, g, b, int(a * opacity))


def _calculate_box_height(
    full_text: str,
    text_font: ImageFont.FreeTypeFont,
    max_width: int,
    has_name: bool,
) -> int:
    lines = _wrap_text(full_text, text_font, max_width)
    text_height = len(lines) * (FONT_SIZE + LINE_SPACING)
    name_height = (NAME_FONT_SIZE + NAME_LINE_SPACING) if has_name else 0
    return name_height + text_height + (BOX_PADDING * 2)


def _calculate_box_height_scaled(
    full_text: str,
    text_font: ImageFont.FreeTypeFont,
    max_width: int,
    has_name: bool,
    scale: int,
) -> int:
    lines = _wrap_text(full_text, text_font, max_width)
    text_height = len(lines) * (FONT_SIZE + LINE_SPACING) * scale
    name_height = (NAME_FONT_SIZE + NAME_LINE_SPACING) * scale if has_name else 0
    return name_height + text_height + (BOX_PADDING * 2 * scale)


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


def render_caption_frame(  # noqa: PLR0913
    words: list[str],
    word_opacities: list[float],
    box_type: BoxType,
    style: SubtitleStyle,
    character_name: str | None = None,
    box_opacity: float = 1.0,
) -> Image.Image:
    s = SUPERSAMPLE_SCALE
    frame = Image.new("RGBA", (FRAME_WIDTH * s, FRAME_HEIGHT * s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(frame, mode="RGBA")

    margin_h = int(FRAME_WIDTH * s * BOX_MARGIN_H_PERCENT)
    margin_bottom = int(FRAME_HEIGHT * s * BOX_MARGIN_BOTTOM_PERCENT)
    padding = BOX_PADDING * s

    box_x1 = margin_h
    box_x2 = FRAME_WIDTH * s - margin_h
    max_width = box_x2 - box_x1 - (padding * 2)

    text_font = _load_font(DEFAULT_FONT, FONT_SIZE * s)
    full_text = " ".join(words)
    box_height = _calculate_box_height_scaled(
        full_text, text_font, max_width, bool(character_name), s
    )

    box_y2 = FRAME_HEIGHT * s - margin_bottom
    box_y1 = box_y2 - box_height

    bg_color = _hex_to_rgba(style.background)
    bg_with_opacity = _apply_opacity(bg_color, box_opacity)
    draw_box(
        draw,
        (box_x1, box_y1, box_x2, box_y2),
        box_type,
        f"#{bg_with_opacity[0]:02x}{bg_with_opacity[1]:02x}{bg_with_opacity[2]:02x}{bg_with_opacity[3]:02x}",
    )

    text_x = box_x1 + padding
    text_y = box_y1 + padding

    if character_name:
        name_font = _load_font(BOLD_FONT, NAME_FONT_SIZE * s)
        name_color = _hex_to_rgba(style.name_color)
        name_with_opacity = _apply_opacity(name_color, box_opacity)
        draw.text(
            (text_x, text_y),
            character_name.upper(),
            font=name_font,
            fill=name_with_opacity,
            stroke_width=s,
            stroke_fill=(0, 0, 0, int(128 * box_opacity)),
        )
        text_y += (NAME_FONT_SIZE + NAME_LINE_SPACING) * s

    text_color = _hex_to_rgba(style.text_color)
    line_indices = _wrap_words_with_indices(words, text_font, max_width)

    for word_indices in line_indices:
        x = text_x
        for idx in word_indices:
            word = words[idx]
            opacity = word_opacities[idx] * box_opacity
            if opacity > 0:
                color = _apply_opacity(text_color, opacity)
                draw.text(
                    (x, text_y),
                    word,
                    font=text_font,
                    fill=color,
                    stroke_width=s,
                    stroke_fill=(0, 0, 0, int(128 * opacity)),
                )
            bbox = text_font.getbbox(word + " ")
            x += bbox[2] - bbox[0]
        text_y += (FONT_SIZE + LINE_SPACING) * s

    return frame.resize((FRAME_WIDTH, FRAME_HEIGHT), Image.Resampling.LANCZOS)


def _wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current_line: list[str] = []

    for word in words:
        test_line = " ".join([*current_line, word])
        bbox = font.getbbox(test_line)
        width = bbox[2] - bbox[0]
        if width <= max_width:
            current_line.append(word)
        else:
            if current_line:
                lines.append(" ".join(current_line))
            current_line = [word]

    if current_line:
        lines.append(" ".join(current_line))

    return lines


def render_effect_frame(
    text: str,
    style: SubtitleStyle,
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

    bg_color = _hex_to_rgba(style.background)
    bg_with_opacity = _apply_opacity(bg_color, opacity)
    draw.rectangle((box_x1, box_y1, box_x2, box_y2), fill=bg_with_opacity)

    center_x = FRAME_WIDTH * s // 2
    center_y = FRAME_HEIGHT * s // 2

    text_color = _hex_to_rgba(style.text_color)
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

    return frame.resize((FRAME_WIDTH, FRAME_HEIGHT), Image.Resampling.LANCZOS)
