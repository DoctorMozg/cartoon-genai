# Subtitles & Text Overlay

## Overview

Motion comics need text overlays that feel cinematic but work with video. Traditional speech bubbles are problematic for close-ups and dynamic shots, so we use **kinetic caption boxes** instead.

## Pipeline Position: Stage 6 (Export)

Subtitles are rendered during the Export stage, after video clips are ready.

```
1. Group → 2. Script → 3. Audio → 4. Scenes → 5. Animate → 6. Export
                          ↓                                    ↓
                    timing.yaml ─────────────────────────→ Subtitle
                                                          Rendering
```

**Why Export stage:**

- Timing data available from Audio (stage 3)
- Video clips ready from Animate (stage 5)
- FFmpeg already used for final assembly
- Subtitle overlay fits naturally into export flow

**Export substeps with subtitles:**

```
For each scene clip:
  1. Load video clip (from Animate)
  2. Load timing YAML (from Audio)
  3. Load scene data (for box_type, character)
  4. Render subtitle frames (PIL)        ← Subtitle step
  5. Overlay subtitles onto clip (FFmpeg) ← Subtitle step
  6. Apply transitions

Then:
  7. Concatenate all clips
  8. Add background music
  9. Output final.mp4
```

## Kinetic Caption Boxes

Inspired by graphic novel narration boxes.

### Visual Style

```
┌─────────────────────────────────────┐
│  "The city had a way of            │
│   swallowing people whole."        │
│                          — NARRATOR │
└─────────────────────────────────────┘
```

**Design Elements:**

- Box shape determined by `box_type` in script
- Semi-transparent dark background (70-80% opacity)
- Main text left-aligned
- Character name right-aligned in bottom corner
- Consistent position (bottom third, safe zone)
- Character-specific accent colors from group definition

## Box Types

Scriptwriter specifies `box_type` per scene to match the emotional tone.

### Neutral

| Box Type | Shape | Use Case |
|----------|-------|----------|
| `speech` | Simple rectangle | Normal dialogue, statements |
| `thought` | Rounded corners (12px) | Internal monologue, reflections |
| `whisper` | Thin border, lighter bg | Quiet speech, secrets |
| `shout` | Thick border, bold text | Yelling, commands, emphasis |
| `radio` | Dashed border | Phone calls, radio, intercom |
| `flashback` | Wavy edges, sepia tint | Memories, past events |

### Dark / Dramatic

| Box Type | Shape | Use Case |
|----------|-------|----------|
| `fear` | Jagged/rough edges | Panic, terror, shock |
| `cold` | Sharp corners, icy tint | Coldness, detachment, threat |
| `dramatic` | Double border, high contrast | Key revelations, climax moments |
| `dying` | Fading edges, irregular | Last words, fading consciousness |
| `sinister` | Dark gradient, red accent | Villain speech, evil intent |

### Positive / Fun

| Box Type | Shape | Use Case |
|----------|-------|----------|
| `happy` | Rounded, warm glow | Joy, excitement, celebration |
| `love` | Soft edges, pink tint | Romance, affection, care |
| `excited` | Bouncy corners, bright | Enthusiasm, discovery, adventure |
| `silly` | Wobbly edges | Comedy, jokes, sarcasm |
| `dream` | Cloud-like, soft blur | Dreams, wishes, imagination |
| `magic` | Sparkle border, gradient | Fantasy, spells, wonder |
| `victory` | Bold, golden accent | Success, achievement, triumph |

### Visual Examples

**speech** - Clean rectangle:

```
┌─────────────────────────────────────┐
│  "I found the body in the tunnels."│
└─────────────────────────────────────┘
```

**thought** - Soft rounded:

```
╭─────────────────────────────────────╮
│  Something wasn't right about this. │
╰─────────────────────────────────────╯
```

**fear** - Jagged edges:

```
╔═╤═══════════════════════════════╤═╗
║  "They're right behind me..."    ║
╚═╧═══════════════════════════════╧═╝
```

**radio** - Dashed border:

```
┌ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┐
  "Copy that. We're on our way."
└ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ─ ┘
```

**dramatic** - Double border:

```
╔═══════════════════════════════════════╗
║ ┌───────────────────────────────────┐ ║
║ │  "You killed him. I saw you."     │ ║
║ └───────────────────────────────────┘ ║
╚═══════════════════════════════════════╝
```

## Animations

### Box Fade-In / Fade-Out (Always Applied)

The entire caption box (background + text + name) fades in when speech starts and fades out after speech ends.

| Phase | Duration | Description |
|-------|----------|-------------|
| Fade-in | 150ms | Box appears as first word starts |
| Visible | speech duration | Box stays fully visible |
| Hold | 500ms | Box remains after last word |
| Fade-out | 200ms | Box disappears smoothly |

**Timeline Example (3.5s speech):**

```
0.00s ──┬── Fade-in starts (0% opacity)
0.15s ──┴── Fade-in complete (100% opacity)
        │
        │   Speech plays, words appear
        │
3.50s ──┬── Last word ends
4.00s ──┴── Hold complete, fade-out starts
4.20s ────── Fade-out complete (0% opacity)
```

**Implementation:**

```python
def get_box_opacity(
    current_time: float,
    speech_start: float,
    speech_end: float,
) -> float:
    FADE_IN_DURATION = 0.15
    FADE_OUT_DURATION = 0.20
    HOLD_AFTER_SPEECH = 0.50

    # Before speech starts
    if current_time < speech_start:
        return 0.0

    # Fade-in phase
    fade_in_end = speech_start + FADE_IN_DURATION
    if current_time < fade_in_end:
        progress = (current_time - speech_start) / FADE_IN_DURATION
        return progress

    # Visible phase (during speech + hold)
    hold_end = speech_end + HOLD_AFTER_SPEECH
    if current_time < hold_end:
        return 1.0

    # Fade-out phase
    fade_out_end = hold_end + FADE_OUT_DURATION
    if current_time < fade_out_end:
        progress = (current_time - hold_end) / FADE_OUT_DURATION
        return 1.0 - progress

    # After fade-out
    return 0.0
```

### Word Fade-In

Each word fades in as it appears (typewriter + fade):

| Parameter | Value |
|-----------|-------|
| Word fade duration | 80ms |
| Previous words | Full opacity |
| Current word | Animating 0% → 100% |

```python
def get_word_opacity(word: WordTiming, current_time: float) -> float:
    WORD_FADE_MS = 0.08  # 80ms

    if current_time < word.start:
        return 0.0

    elapsed = current_time - word.start
    if elapsed >= WORD_FADE_MS:
        return 1.0

    return elapsed / WORD_FADE_MS  # Linear fade
```

### Box-Specific Animations

Some box types have unique animations:

| Box Type | Special Animation |
|----------|-------------------|
| `fear` | Subtle shake/jitter (±2px random offset) |
| `flashback` | Slow pulse (opacity 70-90%) |
| `dying` | Progressive fade (starts at 80%, ends at 40%) |
| `radio` | Static flicker (occasional opacity dip) |
| `sinister` | Slow dark pulse |
| `excited` | Gentle bounce (±3px vertical) |
| `silly` | Wobbly rotation (±2°) |
| `dream` | Soft float (slow vertical drift) |
| `magic` | Sparkle shimmer (border glow pulse) |
| `victory` | Golden glow pulse |

## Animation Style: Typewriter

Words appear one by one, synchronized with speech using timing data.

```
Frame 0.0s:  "The"
Frame 0.15s: "The city"
Frame 0.40s: "The city had"
Frame 0.55s: "The city had a"
...
```

**Why Typewriter:**

- Cinematic feel, fits noir genre
- Evokes detective reports, telegrams, old newspapers
- Readable and clear

## Script Integration

### Scene Schema Extension

```yaml
scenes:
  - id: 1
    character: narrator
    text: "The city had a way of swallowing people whole."
    box_type: thought  # NEW: caption box style
    # ... other fields

  - id: 5
    character: jack_malone
    text: "[fearful] They're right behind me..."
    box_type: fear  # Matches the emotional content
```

### Scriptwriter Guidance

Add to `script.j2` template:

```
## Caption Box Types

Choose `box_type` based on emotional content:

### Neutral
| box_type | When to use |
|----------|-------------|
| speech | Default for normal dialogue |
| thought | Narrator internal, memories, reflections |
| whisper | Secrets, quiet moments, intimacy |
| shout | Arguments, commands, urgent warnings |
| radio | Phone calls, radio, intercom |
| flashback | Memories, past events, backstory |

### Dark / Dramatic
| box_type | When to use |
|----------|-------------|
| fear | Panic, terror, chase scenes |
| cold | Threats, detachment, villain moments |
| dramatic | Key revelations, climax, turning points |
| dying | Last words, fading consciousness |
| sinister | Villain speech, evil plans |

### Positive / Fun
| box_type | When to use |
|----------|-------------|
| happy | Joy, excitement, good news |
| love | Romance, affection, heartfelt moments |
| excited | Discovery, adventure, enthusiasm |
| silly | Comedy, jokes, playful moments |
| dream | Wishes, imagination, fantasy |
| magic | Spells, wonder, supernatural |
| victory | Success, achievement, triumph |
```

## Character Styles (Group Definition)

Subtitle colors are defined in `group.yaml`, not subtitle config. Each character has consistent visual identity across all episodes.

### Group Schema Extension

```yaml
# group.yaml
characters:
  - id: jack_malone
    name: "Jack Malone"
    voice_id: "abc123"
    subtitle_style:
      background: "#14284080"    # Dark blue, 50% opacity
      text_color: "#FFFFFF"
      name_color: "#4A90D9"
      show_name: true

  - id: vivian_cross
    name: "Vivian Cross"
    voice_id: "def456"
    subtitle_style:
      background: "#3C141E80"
      text_color: "#FFFFFF"
      name_color: "#D94A5A"
      show_name: true

narrator:
  voice_id: "ghi789"
  subtitle_style:
    background: "#1E1E1E80"
    text_color: "#FFFFFF"
    name_color: "#888888"
    show_name: false

# Single style for all guest characters
guest_subtitle_style:
  background: "#2A2A2A80"
  text_color: "#FFFFFF"
  name_color: "#AAAAAA"
  show_name: true
```

### Color Guidelines

- **Background:** Dark, desaturated, 50-80% opacity (last 2 hex digits)
- **Text:** Always white (`#FFFFFF`) for readability
- **Name accent:** Lighter version of character's theme color
- **Keep distinct but subtle** - viewers should recognize characters without distraction

### Hex Color Format

All colors use hex strings with optional alpha:

- `#RRGGBB` - Opaque color
- `#RRGGBBAA` - With alpha (00=transparent, FF=opaque)

Examples:

- `#1E1E1ECC` - Dark grey, 80% opacity
- `#14284080` - Dark blue, 50% opacity

## Box Positioning

```
┌─────────────────────────┐
│                         │
│                         │
│      SCENE IMAGE        │
│                         │
│                         │
├─────────────────────────┤  ← Safe zone starts
│  ┌───────────────────┐  │
│  │  Caption box      │  │  ← Bottom 15-20% of frame
│  └───────────────────┘  │
└─────────────────────────┘
```

**Safe Zone Rules:**

- Caption box in bottom 15-20% of frame
- Horizontal padding: 5% from edges
- Never overlaps with face detection zone (top 60%)

## Technical Implementation: PIL Rendering

### Rendering Pipeline

```
Timing YAML → PIL Frame Renderer → PNG frames → FFmpeg overlay → Final video
```

### Frame Generation

For each video frame at time `t`:

1. Find all words where `word.start <= t`
2. Get character style from group
3. Get box type from scene
4. Calculate box and word opacities (fade animations)
5. Render caption box with accumulated text
6. Export as RGBA PNG

### Box Type Renderer

```python
from enum import Enum
from PIL import Image, ImageDraw

class BoxType(str, Enum):
    # Neutral
    SPEECH = "speech"
    THOUGHT = "thought"
    WHISPER = "whisper"
    SHOUT = "shout"
    RADIO = "radio"
    FLASHBACK = "flashback"
    # Dark
    FEAR = "fear"
    COLD = "cold"
    DRAMATIC = "dramatic"
    DYING = "dying"
    SINISTER = "sinister"
    # Positive
    HAPPY = "happy"
    LOVE = "love"
    EXCITED = "excited"
    SILLY = "silly"
    DREAM = "dream"
    MAGIC = "magic"
    VICTORY = "victory"

def draw_box(
    draw: ImageDraw.Draw,
    rect: tuple[int, int, int, int],
    box_type: BoxType,
    fill: str,
    border: str | None = None,
    opacity: float = 1.0,
) -> None:
    x1, y1, x2, y2 = rect

    if box_type == BoxType.SPEECH:
        draw.rectangle(rect, fill=fill, outline=border, width=2)

    elif box_type == BoxType.THOUGHT:
        draw.rounded_rectangle(rect, radius=12, fill=fill)

    elif box_type == BoxType.WHISPER:
        draw.rounded_rectangle(rect, radius=4, fill=fill, outline=border, width=1)

    elif box_type == BoxType.SHOUT:
        draw.rectangle(rect, fill=fill, outline=border, width=4)

    elif box_type == BoxType.FEAR:
        points = _generate_jagged_rect(x1, y1, x2, y2, jag_size=8)
        draw.polygon(points, fill=fill)

    elif box_type == BoxType.COLD:
        draw.rectangle(rect, fill=fill, outline="#88CCFF", width=2)

    elif box_type == BoxType.FLASHBACK:
        points = _generate_wavy_rect(x1, y1, x2, y2, wave_size=6)
        draw.polygon(points, fill=fill)

    elif box_type == BoxType.RADIO:
        _draw_dashed_rect(draw, rect, fill=fill, dash_length=10)

    elif box_type == BoxType.DRAMATIC:
        draw.rectangle(rect, outline=border, width=3)
        inner = (x1 + 6, y1 + 6, x2 - 6, y2 - 6)
        draw.rectangle(inner, fill=fill, outline=border, width=2)

    elif box_type == BoxType.DYING:
        # Irregular edges with lower opacity
        points = _generate_irregular_rect(x1, y1, x2, y2)
        draw.polygon(points, fill=fill)
```

### FFmpeg Overlay

```bash
ffmpeg -i video.mp4 -framerate 24 -i subtitles/frame_%04d.png \
    -filter_complex "[0:v][1:v]overlay=0:0" \
    -c:a copy output.mp4
```

### Implementation Files

```
cartoon_genai/
├── subtitles/
│   ├── __init__.py
│   ├── renderer.py      # PIL caption box rendering
│   ├── box_types.py     # Box shape implementations
│   ├── animations.py    # Fade, shake, pulse effects
│   ├── generator.py     # Frame sequence generation
│   └── constants.py     # Font path, sizes, margins
```

## Timing Data Source

From `audio/timing.py`:

```yaml
# scene_001_dialogue.timing.yaml
text: "The city had a way of swallowing people whole."
duration: 3.45
words:
  - word: "The"
    start: 0.0
    end: 0.12
  - word: "city"
    start: 0.15
    end: 0.38
  - word: "had"
    start: 0.42
    end: 0.55
```

## Typography

### Font: Courier Prime

- Monospace feels like typed reports (noir aesthetic)
- Highly readable at small sizes
- Free and open source
- Download: <https://fonts.google.com/specimen/Courier+Prime>

### Text Formatting

- **Max characters per line:** 40 (for vertical video)
- **Max lines:** 2
- **Line break strategy:** Break at natural pauses
- **Font size:** 48px (4% of 1920px height)
- **Name font size:** 40px
