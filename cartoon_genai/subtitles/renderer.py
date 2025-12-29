from __future__ import annotations

from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from cartoon_genai.groups.schemas.group import SubtitleStyle
from cartoon_genai.subtitles.box_types import BoxType, draw_box
from cartoon_genai.subtitles.constants import (
    BOLD_FONT,
    BOX_MARGIN_BOTTOM_PERCENT,
    BOX_MARGIN_H_PERCENT,
    BOX_PADDING,
    BOX_TOP_PADDING_FACTOR,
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


def get_box_layout(
    words: list[str],
    character_name: str | None = None,
) -> tuple[int, int]:
    """Calculate the dimensions (width, height) of the subtitle box for the given content."""
    s = SUPERSAMPLE_SCALE
    margin_h = int(FRAME_WIDTH * s * BOX_MARGIN_H_PERCENT)
    padding = BOX_PADDING * s
    max_width_allowed = FRAME_WIDTH * s - (2 * margin_h) - (2 * padding)
    text_font = _load_font(DEFAULT_FONT, FONT_SIZE * s)

    line_indices = _wrap_words_with_indices(words, text_font, max_width_allowed)

    max_line_width = 0
    for indices in line_indices:
        current_line_width = 0
        for idx in indices:
            word = words[idx]
            bbox = text_font.getbbox(word + " ")
            current_line_width += bbox[2] - bbox[0]
        
        if indices:
            last_word = words[indices[-1]]
            bbox_with_space = text_font.getbbox(last_word + " ")
            bbox_word_only = text_font.getbbox(last_word)
            space_diff = (bbox_with_space[2] - bbox_with_space[0]) - (
                bbox_word_only[2] - bbox_word_only[0]
            )
            current_line_width -= space_diff
        max_line_width = max(max_line_width, current_line_width)

    name_width = 0
    name_height_val = 0
    if character_name:
        name_font = _load_font(BOLD_FONT, NAME_FONT_SIZE * s)
        bbox = name_font.getbbox(character_name.upper())
        name_width = bbox[2] - bbox[0]
        name_height_val = (NAME_FONT_SIZE + NAME_LINE_SPACING) * s

    content_width = max(max_line_width, name_width)
    box_width = content_width + (padding * 2)

    # Use smaller top padding visually
    top_padding = int(padding * BOX_TOP_PADDING_FACTOR)
    text_height = len(line_indices) * (FONT_SIZE + LINE_SPACING) * s
    total_box_height = name_height_val + text_height + top_padding + padding

    return box_width, int(total_box_height)


def render_caption_frame(  # noqa: PLR0913
    words: list[str],
    word_opacities: list[float],
    box_type: BoxType,
    style: SubtitleStyle,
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

    # 1. Wrap words
    line_indices = _wrap_words_with_indices(words, text_font, max_width_allowed)

    # 2. Calculate actual content width based on drawing metric
    max_line_width = 0
    line_widths = []

    for indices in line_indices:
        # Sum of word widths as calculated during drawing (including spaces)
        current_line_width = 0
        for idx in indices:
            word = words[idx]
            bbox = text_font.getbbox(word + " ")
            current_line_width += bbox[2] - bbox[0]
        # Remove trailing space contribution from the last word for centering?
        # Actually existing drawing logic adds trailing space for all words.
        # But visually, the last space is invisible.
        # However, to keep drawing logic simple, we'll center based on the full advanced width
        # or adjust the last word.
        # Let's adjust:
        if indices:
            last_word = words[indices[-1]]
            bbox_with_space = text_font.getbbox(last_word + " ")
            bbox_word_only = text_font.getbbox(last_word)
            # The difference is the space width
            space_diff = (bbox_with_space[2] - bbox_with_space[0]) - (
                bbox_word_only[2] - bbox_word_only[0]
            )
            current_line_width -= space_diff

        line_widths.append(current_line_width)
        max_line_width = max(max_line_width, current_line_width)

    # 3. Calculate Box Dimensions
    natural_width, natural_height = get_box_layout(words, character_name)
    
    box_width = override_width if override_width is not None else natural_width
    total_box_height = override_height if override_height is not None else natural_height

    # Recalculate name height for drawing logic only (used for Y positioning)
    # The actual box size is already determined above
    name_height_val = 0
    name_width = 0
    if character_name:
        name_font = _load_font(BOLD_FONT, NAME_FONT_SIZE * s)
        bbox = name_font.getbbox(character_name.upper())
        name_width = bbox[2] - bbox[0]
        name_height_val = (NAME_FONT_SIZE + NAME_LINE_SPACING) * s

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

    # 4. Draw Content (Centered)
    center_x = box_x1 + (box_width // 2)
    # Use smaller top padding
    top_padding = int(padding * BOX_TOP_PADDING_FACTOR)
    current_y = box_y1 + top_padding

    if character_name:
        name_x = center_x - (name_width // 2)
        name_font = _load_font(BOLD_FONT, NAME_FONT_SIZE * s)
        # Use default name color
        name_color = _hex_to_rgba(DEFAULT_NAME_COLOR)
        name_with_opacity = _apply_opacity(name_color, box_opacity)
        
        # Remove manual offset since we adjusted padding
        draw.text(
            (name_x, current_y),
            character_name.upper(),
            font=name_font,
            fill=name_with_opacity,
            stroke_width=s,
            stroke_fill=(0, 0, 0, int(128 * box_opacity)),
        )
        current_y += name_height_val

    # Use default text color
    text_color = _hex_to_rgba(DEFAULT_TEXT_COLOR)

    for i, indices in enumerate(line_indices):
        line_width = line_widths[i]
        # Start X for this line to be centered
        current_x = center_x - (line_width // 2)

        for idx in indices:
            word = words[idx]
            opacity = word_opacities[idx] * box_opacity
            if opacity > 0:
                color = _apply_opacity(text_color, opacity)
                # Removed stroke_fill for cleaner look on white background, or keep it minimal?
                # Keeping stroke but making it match text color or transparent might be better for comic look.
                # Standard comic lettering is black on white without outline, or simple black.
                # The existing code adds a drop shadow/stroke. Let's keep it but maybe thinner or removed if requested?
                # User asked for "white background and black text. More like in comics."
                # Comic text usually doesn't have a stroke unless it's an effect.
                # Let's remove the stroke for standard text to make it crisp black.
                draw.text(
                    (current_x, current_y),
                    word,
                    font=text_font,
                    fill=color,
                    # stroke_width=s,
                    # stroke_fill=(0, 0, 0, int(128 * opacity)),
                )
            bbox = text_font.getbbox(word + " ")
            current_x += bbox[2] - bbox[0]
        current_y += (FONT_SIZE + LINE_SPACING) * s

    if s == 1:
        return frame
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

    # Ignore individual style for now
    bg_color = _hex_to_rgba(DEFAULT_BACKGROUND)
    bg_with_opacity = _apply_opacity(bg_color, opacity)
    r, g, b, a = bg_with_opacity
    fill_hex = f"#{r:02x}{g:02x}{b:02x}{a:02x}"
    
    # Use draw_box for effect frames too, now that BoxType.EFFECT is implemented
    draw_box(draw, (box_x1, box_y1, box_x2, box_y2), BoxType.EFFECT, fill_hex, opacity)

    center_x = FRAME_WIDTH * s // 2
    center_y = FRAME_HEIGHT * s // 2

    # Ignore individual style for now
    text_color = _hex_to_rgba(DEFAULT_TEXT_COLOR)
    color_with_opacity = _apply_opacity(text_color, opacity)
    draw.text(
        (center_x, center_y),
        text,
        font=font,
        fill=color_with_opacity,
        anchor="mm",
        # Effect text usually has a stroke to stand out, even in comics
        stroke_width=3 * s,
        stroke_fill=(0, 0, 0, int(200 * opacity)),
    )

    if s == 1:
        return frame
    return frame.resize((FRAME_WIDTH, FRAME_HEIGHT), Image.Resampling.LANCZOS)
