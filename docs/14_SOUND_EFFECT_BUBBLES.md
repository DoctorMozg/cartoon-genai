# Sound Effect Bubbles (SFX Bubbles)

## Overview

Comic-style sound effect graphics ("BOOM!", "CRASH!", "WHOOSH!") generated using **Phoenix** model via Leonardo.AI. These overlay on scene videos during the subtitle phase, enhancing visual storytelling.

Unlike rendered text subtitles, SFX bubbles are AI-generated images with stylized typography and decorative elements.

**Key Design:** SFX bubbles are pre-generated at the **group level** (like character portraits and style references), ensuring consistent comic style across all episodes. Each group has a library of reusable SFX assets.

## Pipeline Position

### Stage 1: Group Creation (One-time Generation)

```
Group Creation
     ↓
┌─────────────────────────────────────────────────────┐
│  1. Generate SFX Style Reference                    │
│     (base comic effect style for this group)        │
│                    ↓                                │
│  2. Generate All SFX Texts × Styles                 │
│     (BOOM!, CRASH!, etc. in explosion, impact...)   │
│                    ↓                                │
│  3. Validate Each SFX Image (Claude)                │
│                    ↓                                │
│  4. Remove Backgrounds                              │
│                    ↓                                │
│  5. Store in Group Library                          │
└─────────────────────────────────────────────────────┘
```

### Stage 6: Subtitle Phase (Reuse)

```
1. Group → 2. Script → 3. Audio → 4. Scenes → 5. Animate → 6. Export
                                                              ↓
                                                    ┌─────────────────┐
                                                    │  Load SFX from  │
                                                    │  Group Library  │
                                                    │        ↓        │
                                                    │  Overlay on     │
                                                    │  Video Clip     │
                                                    └─────────────────┘
```

## Why Phoenix?

| Feature | Benefit |
|---------|---------|
| Prompt adherence | Excellent at following complex instructions |
| Already in use | Same model used for scene generation |
| Style control | Consistent comic book aesthetic via ControlNets |
| Via Leonardo.AI | Existing API integration |

## Group-Level SFX Library

### Directory Structure

```
library/dead_roads/
├── group.yaml
├── mood_style.png
├── character_style.png
├── location_style.png
├── sfx_style.png              # NEW: SFX style reference
├── sfx/                       # NEW: Pre-generated SFX library
│   ├── explosion/
│   │   ├── boom.png
│   │   ├── kaboom.png
│   │   ├── crash.png
│   │   └── bang.png
│   ├── impact/
│   │   ├── thud.png
│   │   ├── wham.png
│   │   ├── pow.png
│   │   └── smash.png
│   ├── whoosh/
│   │   ├── swoosh.png
│   │   ├── whoosh.png
│   │   └── zoom.png
│   └── ... (other styles)
├── stan_volkov.png
└── daria_orozova.png
```

### Group Schema Extension

```yaml
# group.yaml
id: dead_roads
name: "Dead Roads"
style:
  art_direction: "Post-apocalyptic, gritty..."
  # ...existing style config...

# NEW: SFX configuration
sfx:
  style_image: sfx_style.png    # Style reference for SFX generation
  texts:                         # Pre-defined SFX texts per style
    explosion:
      - "BOOM!"
      - "KABOOM!"
      - "CRASH!"
      - "BANG!"
      - "BLAM!"
    impact:
      - "THUD!"
      - "WHAM!"
      - "POW!"
      - "SMASH!"
      - "CRUNCH!"
    whoosh:
      - "SWOOSH!"
      - "WHOOSH!"
      - "ZOOM!"
      - "FWOOSH!"
    scream:
      - "AAAH!"
      - "NOOO!"
      - "HELP!"
    electric:
      - "BZZT!"
      - "ZAP!"
      - "CRACKLE!"
    splash:
      - "SPLASH!"
      - "SPLAT!"
      - "DRIP!"
    crack:
      - "CRACK!"
      - "SNAP!"
      - "BREAK!"
    thud:
      - "THUMP!"
      - "CLUNK!"
      - "STOMP!"
```

### SFX Style Reference

First, generate a style reference image for SFX:

```python
# cartoon_genai/sfx/generator.py

SFX_STYLE_PROMPT = """
Comic book sound effect style sheet showing multiple example effects:
explosive starburst shape, jagged impact lines, motion swooshes.
Bold outlined letters, dynamic angles, vibrant colors.
White background, professional comic art style.
"""

async def generate_sfx_style_reference(
    group: Group,
    output_path: Path,
) -> Path:
    """Generate SFX style reference for the group."""
    client = LeonardoClient()
    
    # Use group's mood_style as base reference
    style_image_id = await client.upload_image(group.mood_style_path)
    
    image_bytes = await client.generate_image(
        prompt=SFX_STYLE_PROMPT + ", " + group.style.art_direction,
        width=1024,
        height=1024,
        style_image_id=style_image_id,
    )
    
    output_path.write_bytes(image_bytes)
    return output_path
```

## Script Integration

### Using SFX in Scenes

Scripts reference SFX from the group library by text and style:

```yaml
scenes:
  - id: 5
    scene_type: effect
    location: rooftop
    visual_prompt: "Explosion erupts from building"
    audio_prompt: "massive explosion, debris falling"
    sfx_bubble:
      text: "KABOOM!"      # Must exist in group's sfx/explosion/
      style: explosion
      position: center
      size: large

  - id: 12
    scene_type: dialogue
    character: stan_volkov
    text: "Did you hear that?"
    sfx_bubble:
      text: "CRASH!"       # Must exist in group's sfx/impact/
      style: impact
      position: top_right
      size: medium
```

**Note:** The `text` must match an SFX in the group's library. If not found, a warning is logged and no SFX is overlaid.

### SFX Bubble Schema

```python
# cartoon_genai/sfx/schemas.py
from pydantic import BaseModel
from typing import Literal

SfxStyle = Literal[
    "explosion",     # Jagged edges, red/orange/yellow
    "impact",        # Sharp angles, white/gray with motion lines
    "whoosh",        # Curved, speed lines, blue/white
    "scream",        # Jagged, red/black, horror style
    "whisper",       # Soft edges, gray/white, faded
    "electric",      # Zigzag, yellow/blue, sparks
    "splash",        # Wavy edges, blue/white drops
    "crack",         # Fracture lines, gray/black
    "thud",          # Heavy, bold, brown/gray
    "heartbeat",     # Pulsing, red, organic curves
]

SfxPosition = Literal[
    "center",
    "top_left", "top_center", "top_right",
    "bottom_left", "bottom_center", "bottom_right",
]

SfxSize = Literal["small", "medium", "large"]


class SfxBubble(BaseModel):
    text: str                           # Must exist in group library
    style: SfxStyle = "impact"
    position: SfxPosition = "center"
    size: SfxSize = "medium"
    rotation: float = 0.0               # degrees, -45 to 45


class SfxConfig(BaseModel):
    """SFX configuration in group.yaml"""
    style_image: str = "sfx_style.png"
    texts: dict[str, list[str]]         # style -> list of texts
```

### Default SFX Library

```python
# cartoon_genai/sfx/constants.py

DEFAULT_SFX_TEXTS = {
    "explosion": [
        "BOOM!", "KABOOM!", "CRASH!", "BANG!", "BLAM!",
        "KAPOW!", "WHAM!", "EXPLODE!",
    ],
    "impact": [
        "THUD!", "WHAM!", "POW!", "SMASH!", "CRUNCH!",
        "BAM!", "SLAM!", "PUNCH!",
    ],
    "whoosh": [
        "SWOOSH!", "WHOOSH!", "ZOOM!", "FWOOSH!",
        "SWISH!", "RUSH!",
    ],
    "scream": [
        "AAAH!", "NOOO!", "HELP!", "SCREAM!",
        "EEEK!", "YIKES!",
    ],
    "electric": [
        "BZZT!", "ZAP!", "CRACKLE!", "SPARK!",
        "SHOCK!", "ZZZT!",
    ],
    "splash": [
        "SPLASH!", "SPLAT!", "DRIP!", "PLOP!",
        "SPLOOSH!",
    ],
    "crack": [
        "CRACK!", "SNAP!", "BREAK!", "SHATTER!",
        "CREAK!",
    ],
    "thud": [
        "THUMP!", "CLUNK!", "STOMP!", "BONK!",
        "KNOCK!",
    ],
    "whisper": [
        "SHHH!", "PSST!", "WHISPER...",
    ],
    "heartbeat": [
        "THUMP THUMP!", "BA-DUM!", "BEAT!",
    ],
}
```

## Generation Pipeline (Group Level)

SFX bubbles are generated once per group, using the group's style reference for consistency.

### Step 1: Generate SFX Style Reference

```python
# cartoon_genai/sfx/generator.py

async def generate_sfx_style_image(group_path: Path) -> Path:
    """Generate SFX style reference based on group's mood style."""
    client = LeonardoClient()
    
    mood_style_path = group_path / "mood_style.png"
    style_image_id = await client.upload_image(mood_style_path)
    
    prompt = (
        "Comic book sound effect style examples, "
        "explosive starburst, impact lines, motion swooshes, "
        "bold outlined letters, dynamic composition, "
        "white background, isolated elements"
    )
    
    image_bytes = await client.generate_image(
        prompt=prompt,
        width=1024,
        height=1024,
        style_image_id=style_image_id,
    )
    
    output_path = group_path / "sfx_style.png"
    output_path.write_bytes(image_bytes)
    return output_path
```

### Step 2: Generate All SFX for Group

```python
# cartoon_genai/sfx/generator.py
from cartoon_genai.commons.leonardo import LeonardoClient

SFX_SIZE = (768, 768)  # Square for flexible positioning

STYLE_PROMPTS = {
    "explosion": "comic book explosion effect, jagged star burst, red orange yellow gradient, motion lines radiating outward, bold black outline",
    "impact": "comic book impact effect, sharp angular burst, white gray, speed lines, bold black outline, dynamic",
    "whoosh": "comic book speed effect, curved motion lines, blue white gradient, wind swoosh, dynamic movement",
    "scream": "horror comic scream effect, jagged edges, red black, distorted, frightening",
    "whisper": "soft whisper effect, gentle gray, faded edges, quiet, subtle",
    "electric": "electric shock effect, zigzag lightning, yellow blue sparks, comic style",
    "splash": "water splash effect, blue white, wavy edges, droplets, comic style",
    "crack": "breaking crack effect, fracture lines, gray black, sharp edges",
    "thud": "heavy impact effect, bold block letters, brown gray, solid",
    "heartbeat": "heartbeat pulse effect, red organic curves, rhythmic, pulsing",
}


async def generate_sfx_bubble(
    text: str,
    style: str,
    sfx_style_image_id: str,
    art_direction: str,
) -> bytes:
    """Generate a single SFX bubble with style reference."""
    client = LeonardoClient()
    
    style_prompt = STYLE_PROMPTS.get(style, STYLE_PROMPTS["impact"])
    
    prompt = (
        f'Comic book sound effect with the text "{text}" '
        f'in bold stylized letters, {style_prompt}, '
        f'white background, isolated, no other elements, {art_direction}'
    )
    
    return await client.generate_image(
        prompt=prompt,
        width=SFX_SIZE[0],
        height=SFX_SIZE[1],
        style_image_id=sfx_style_image_id,
    )


async def generate_all_sfx_for_group(group: Group, group_path: Path) -> None:
    """Generate all SFX bubbles defined in group config."""
    client = LeonardoClient()
    
    # Upload SFX style reference
    sfx_style_path = group_path / "sfx_style.png"
    if not sfx_style_path.exists():
        await generate_sfx_style_image(group_path)
    sfx_style_id = await client.upload_image(sfx_style_path)
    
    sfx_dir = group_path / "sfx"
    
    for style, texts in group.sfx.texts.items():
        style_dir = sfx_dir / style
        style_dir.mkdir(parents=True, exist_ok=True)
        
        for text in texts:
            # Normalize filename: "BOOM!" -> "boom.png"
            filename = text.lower().rstrip("!?.").replace(" ", "_") + ".png"
            output_path = style_dir / filename
            
            if output_path.exists():
                logger.info("SFX exists, skipping: %s/%s", style, filename)
                continue
            
            logger.info("Generating SFX: %s / %s", style, text)
            
            image_bytes = await generate_sfx_bubble(
                text=text,
                style=style,
                sfx_style_image_id=sfx_style_id,
                art_direction=group.style.art_direction,
            )
            
            output_path.write_bytes(image_bytes)
```

## Step 3: Validation (LLM)

Validate generated SFX images using Claude during group generation. Similar to scene validation pipeline.

### Validation Criteria

| Criterion | Weight | Description |
|-----------|--------|-------------|
| Text accuracy | 40% | Text matches exactly (BOOM vs BOOM!) |
| Style match | 30% | Matches requested style (explosion, impact, etc.) |
| Readability | 20% | Text is clearly legible |
| Clean background | 10% | Background is white/transparent |

### SFX Validator Agent

```python
# cartoon_genai/agents/sfx_validator_agent.py
from pydantic import BaseModel, Field
from pydantic_ai import Agent, BinaryContent

class SfxValidationResult(BaseModel):
    text_correct: bool = Field(description="Does the text match exactly?")
    text_found: str = Field(description="What text is visible in the image?")
    style_score: int = Field(ge=1, le=10, description="How well does style match?")
    is_readable: bool = Field(description="Is the text clearly readable?")
    has_clean_background: bool = Field(description="Is background white/transparent?")
    issues: list[str] = Field(default_factory=list)
    prompt_suggestion: str | None = None


async def validate_sfx(
    image_path: Path,
    expected_text: str,
    expected_style: str,
) -> SfxValidationResult:
    """Validate generated SFX bubble image."""
    prompt = render_template(
        "sfx_validator.j2",
        expected_text=expected_text,
        expected_style=expected_style,
    )
    
    image_bytes, media_type = _compress_for_validation(image_path)
    image_content = BinaryContent(data=image_bytes, media_type=media_type)
    
    agent = Agent(
        model=_get_validation_model(),
        output_type=SfxValidationResult,
        retries=2,
    )
    
    result = await agent.run([image_content, prompt])
    return result.output
```

### Validation Template

```jinja2
{# templates/files/sfx_validator.j2 #}
You are validating a comic-style sound effect bubble image.

## Expected
- Text: "{{ expected_text }}"
- Style: {{ expected_style }}

## Validation Checklist

1. **Text Accuracy**: Does the image show exactly "{{ expected_text }}"?
   - Watch for: missing punctuation, wrong letters, extra characters
   
2. **Style Match**: Does it look like a {{ expected_style }} effect?
   - explosion: jagged edges, warm colors (red/orange/yellow)
   - impact: sharp angles, cool colors (white/gray)
   - whoosh: curved lines, motion blur effect
   
3. **Readability**: Can you easily read the text at a glance?

4. **Background**: Is the background clean (white or transparent)?

If text is wrong, suggest the exact prompt fix needed.
```

### Validation Flow with Retry (During Group Generation)

```python
# cartoon_genai/sfx/validator.py

MAX_SFX_RETRIES = 3
MIN_ACCEPTABLE_STYLE_SCORE = 7

async def generate_sfx_with_validation(
    output_path: Path,
    text: str,
    style: str,
    sfx_style_image_id: str,
    art_direction: str,
) -> Path:
    """Generate and validate a single SFX bubble."""
    candidates: list[tuple[Path, SfxValidationResult]] = []
    
    for attempt in range(1, MAX_SFX_RETRIES + 1):
        logger.info("SFX generation attempt %d/%d: %s", attempt, MAX_SFX_RETRIES, text)
        
        image_bytes = await generate_sfx_bubble(
            text=text,
            style=style,
            sfx_style_image_id=sfx_style_image_id,
            art_direction=art_direction,
        )
        
        candidate_path = output_path.with_stem(f"{output_path.stem}_candidate{attempt}")
        candidate_path.write_bytes(image_bytes)
        
        result = await validate_sfx(
            candidate_path,
            expected_text=text,
            expected_style=style,
        )
        
        candidates.append((candidate_path, result))
        
        if (result.text_correct 
            and result.style_score >= MIN_ACCEPTABLE_STYLE_SCORE
            and result.is_readable):
            # Success - copy to final path
            candidate_path.rename(output_path)
            _cleanup_candidates(candidates, output_path)
            return output_path
        
        logger.warning(
            "Validation failed: text_correct=%s, style=%d, issues=%s",
            result.text_correct, result.style_score, result.issues
        )
    
    # Select best candidate
    best = _select_best_sfx_candidate(candidates)
    best[0].rename(output_path)
    _cleanup_candidates(candidates, output_path)
    
    logger.warning("Max retries reached for %s, using best candidate", text)
    return output_path


def _select_best_sfx_candidate(
    candidates: list[tuple[Path, SfxValidationResult]]
) -> tuple[Path, SfxValidationResult]:
    """Select best candidate based on validation scores."""
    def score(result: SfxValidationResult) -> int:
        s = result.style_score
        if result.text_correct:
            s += 10
        if result.is_readable:
            s += 5
        if result.has_clean_background:
            s += 2
        return s
    
    return max(candidates, key=lambda c: score(c[1]))
```

## Step 3: Background Removal

### Option A: Leonardo.AI Native (Preferred)

Leonardo.AI offers background removal via API:

```python
# cartoon_genai/sfx/background.py

async def remove_background(image_path: Path) -> bytes:
    """Remove background using Leonardo.AI API."""
    client = LeonardoClient()
    image_id = await client.upload_image(image_path)
    
    async with httpx.AsyncClient(timeout=120.0) as http:
        resp = await http.post(
            f"{BASE_URL}/variations/nobg",
            headers=client._headers(),
            json={"id": image_id},
        )
        resp.raise_for_status()
        
        variation_id = resp.json()["sdNobgJob"]["id"]
    
    # Poll for completion
    result_url = await _poll_nobg(variation_id)
    return await client._download_image(result_url)
```

### Option B: Local (rembg)

Fallback using local library:

```python
# cartoon_genai/sfx/background.py

from rembg import remove
from PIL import Image
import io

def remove_background_local(image_path: Path) -> bytes:
    """Remove background locally using rembg."""
    with Image.open(image_path) as img:
        output = remove(img)
        buffer = io.BytesIO()
        output.save(buffer, format="PNG")
        return buffer.getvalue()
```

### Combined Approach

```python
async def ensure_transparent_background(image_path: Path) -> Path:
    """Ensure image has transparent background."""
    output_path = image_path.with_stem(f"{image_path.stem}_nobg")
    
    try:
        # Try Leonardo.AI first (better quality)
        image_bytes = await remove_background(image_path)
    except Exception as e:
        logger.warning("Leonardo nobg failed, using local: %s", e)
        image_bytes = remove_background_local(image_path)
    
    output_path.write_bytes(image_bytes)
    return output_path
```

## Step 5: Integration (Subtitle Phase)

During the subtitle phase, SFX are loaded from the group library (not generated).

### SFX Lookup from Group Library

```python
# cartoon_genai/sfx/storage.py

def get_sfx_path(group_path: Path, text: str, style: str) -> Path | None:
    """Look up pre-generated SFX from group library."""
    # Normalize text to filename: "BOOM!" -> "boom"
    filename = text.lower().rstrip("!?.").replace(" ", "_") + ".png"
    sfx_path = group_path / "sfx" / style / filename
    
    if sfx_path.exists():
        return sfx_path
    
    logger.warning("SFX not found in library: %s/%s", style, text)
    return None


def get_available_sfx(group_path: Path) -> dict[str, list[str]]:
    """List all available SFX in group library."""
    sfx_dir = group_path / "sfx"
    result: dict[str, list[str]] = {}
    
    if not sfx_dir.exists():
        return result
    
    for style_dir in sfx_dir.iterdir():
        if style_dir.is_dir():
            texts = [
                f.stem.upper() + "!"
                for f in style_dir.glob("*.png")
            ]
            result[style_dir.name] = texts
    
    return result
```

### Position Mapping

```python
# cartoon_genai/sfx/constants.py

FRAME_WIDTH = 1080
FRAME_HEIGHT = 1920

# Position as (x%, y%) of frame
POSITION_COORDS = {
    "top_left": (0.15, 0.15),
    "top_center": (0.50, 0.15),
    "top_right": (0.85, 0.15),
    "center": (0.50, 0.45),
    "bottom_left": (0.15, 0.75),
    "bottom_center": (0.50, 0.75),
    "bottom_right": (0.85, 0.75),
}

SIZE_SCALE = {
    "small": 0.15,   # 15% of frame width
    "medium": 0.25,  # 25% of frame width
    "large": 0.40,   # 40% of frame width
}
```

### SFX Overlay Service

```python
# cartoon_genai/sfx/service.py

from PIL import Image
from pathlib import Path

def overlay_sfx_on_frame(
    frame: Image.Image,
    sfx_image_path: Path,
    position: str,
    size: str,
    rotation: float = 0.0,
) -> Image.Image:
    """Overlay SFX bubble on a single frame."""
    sfx = Image.open(sfx_image_path).convert("RGBA")
    
    # Scale SFX to target size
    target_width = int(FRAME_WIDTH * SIZE_SCALE[size])
    scale = target_width / sfx.width
    new_size = (target_width, int(sfx.height * scale))
    sfx = sfx.resize(new_size, Image.Resampling.LANCZOS)
    
    # Rotate if needed
    if rotation != 0:
        sfx = sfx.rotate(rotation, expand=True, resample=Image.BICUBIC)
    
    # Calculate position
    pos_x, pos_y = POSITION_COORDS[position]
    x = int(FRAME_WIDTH * pos_x - sfx.width / 2)
    y = int(FRAME_HEIGHT * pos_y - sfx.height / 2)
    
    # Composite
    result = frame.copy()
    result.paste(sfx, (x, y), sfx)  # Use alpha channel as mask
    
    return result
```

### Integration with Subtitle Pipeline

Modify `subtitles/pipeline.py` to load SFX from group library:

```python
# cartoon_genai/subtitles/pipeline.py (modified)

from cartoon_genai.sfx.storage import get_sfx_path
from cartoon_genai.sfx.service import overlay_sfx_on_clip

def _process_scene_with_sfx(
    base_path: Path,
    scene: ScriptScene,
    group_path: Path,
) -> None:
    # ... existing subtitle logic ...
    
    # Handle SFX bubbles from group library
    if hasattr(scene, 'sfx_bubble') and scene.sfx_bubble:
        sfx_path = get_sfx_path(
            group_path=group_path,
            text=scene.sfx_bubble.text,
            style=scene.sfx_bubble.style,
        )
        
        if sfx_path:
            overlay_sfx_on_clip(
                clip_path=clip_path,
                sfx_path=sfx_path,
                position=scene.sfx_bubble.position,
                size=scene.sfx_bubble.size,
                rotation=scene.sfx_bubble.rotation,
                output_path=output_path,
            )
        else:
            logger.warning(
                "SFX not found for scene %d: %s/%s",
                scene.id, scene.sfx_bubble.style, scene.sfx_bubble.text
            )
```

### SFX Animation (Pop-in Effect)

```python
# cartoon_genai/sfx/animation.py

def get_sfx_scale_at_time(
    t: float,
    start_time: float,
    pop_duration: float = 0.15,
    hold_duration: float = 0.5,
) -> float:
    """Get scale factor for pop-in animation."""
    elapsed = t - start_time
    
    if elapsed < 0:
        return 0.0
    
    if elapsed < pop_duration:
        # Elastic pop-in: overshoot then settle
        progress = elapsed / pop_duration
        return 1.0 + 0.2 * (1 - progress) * math.sin(progress * math.pi)
    
    if elapsed < pop_duration + hold_duration:
        return 1.0
    
    # Quick fade out
    fade_progress = (elapsed - pop_duration - hold_duration) / 0.1
    return max(0.0, 1.0 - fade_progress)
```

## Output Structure

### Group Library (Generated Once)

```
library/dead_roads/
├── group.yaml
├── sfx_style.png              # SFX style reference
├── sfx/                       # Pre-generated SFX library
│   ├── explosion/
│   │   ├── boom.png           # Transparent PNG
│   │   ├── kaboom.png
│   │   ├── crash.png
│   │   └── bang.png
│   ├── impact/
│   │   ├── thud.png
│   │   ├── wham.png
│   │   └── pow.png
│   ├── whoosh/
│   │   ├── swoosh.png
│   │   └── whoosh.png
│   └── ... (other styles)
└── ...
```

### Episode Output (Using Library)

```
output/the_last_light/01_the_weight_of_silence/
├── subtitled/
│   ├── scene_005.mp4          # Video with SFX overlaid from library
│   └── scene_012.mp4
└── ...
```

## CLI Commands

```bash
# Generate all SFX for a group (run once during group setup)
uv run cartoon group sfx --group dead_roads

# Regenerate specific SFX style
uv run cartoon group sfx --group dead_roads --style explosion

# Regenerate specific SFX text
uv run cartoon group sfx --group dead_roads --style explosion --text "BOOM!"

# List available SFX in group library
uv run cartoon group sfx --group dead_roads --list

# Validate all SFX in group (re-run validation without regenerating)
uv run cartoon group sfx --group dead_roads --validate
```

## Module Structure

```
cartoon_genai/
├── sfx/
│   ├── __init__.py
│   ├── constants.py       # Sizes, positions, default SFX texts
│   ├── schemas.py         # SfxBubble, SfxStyle, SfxConfig
│   ├── generator.py       # Phoenix generation with style reference
│   ├── validator.py       # LLM validation with retry
│   ├── background.py      # Background removal
│   ├── storage.py         # Load/save SFX from group library
│   ├── animation.py       # Pop-in effects
│   └── service.py         # Overlay service for subtitle phase
├── agents/
│   └── sfx_validator_agent.py
├── templates/files/
│   └── sfx_validator.j2
├── groups/
│   └── schemas/
│       └── group.py       # Extended with SfxConfig
└── cli/
    └── group.py           # Extended with sfx subcommand
```

## Constants

```python
# cartoon_genai/sfx/constants.py

# Uses LEONARDO_MODEL_PHOENIX from commons/constants.py

# Frame dimensions (9:16 vertical)
FRAME_WIDTH = 1080
FRAME_HEIGHT = 1920

# SFX generation sizes (multiples of 8 for Leonardo)
SFX_SIZE_SMALL = (512, 512)
SFX_SIZE_MEDIUM = (768, 768)
SFX_SIZE_LARGE = (1024, 768)

# Validation
MAX_SFX_RETRIES = 3
MIN_ACCEPTABLE_STYLE_SCORE = 7

# Animation
SFX_POP_DURATION = 0.15
SFX_HOLD_DURATION = 0.5
SFX_FADE_DURATION = 0.1

# Output
SFX_DIR = "sfx"
SFX_FILE_PATTERN = "scene_{:03d}_sfx.png"
```

## API Costs

| Operation | Cost |
|-----------|------|
| SFX style reference | ~10 credits (once per group) |
| Phoenix generation | ~8-10 credits per SFX |
| Background removal | ~2 credits per SFX |
| Claude Haiku validation | ~$0.001 per validation |

**Per group with default SFX library (~40 SFX images):**
- Style reference: 10 credits
- Generation (worst case 3 retries each): ~1,200 credits
- Validation: ~$0.12
- Background removal: ~80 credits
- **Total: ~1,290 credits + $0.12 (one-time)**

**Per episode: $0** (SFX reused from group library)

## Dependencies

```toml
# pyproject.toml additions
[project.dependencies]
rembg = "^2.0"  # Local background removal fallback
```

## Error Handling

| Error | Handling |
|-------|----------|
| Text rendering failed | Retry with simplified prompt |
| Background removal failed | Use local rembg fallback |
| Leonardo API rate limit | Exponential backoff |
| Validation timeout | Use last candidate |

## Future Enhancements

1. **Ideogram 3.0**: Switch to Ideogram model for better text rendering accuracy
2. **Animation Variants**: Multiple frames for animated SFX (shake, pulse)
3. **Audio Sync**: Trigger SFX at exact audio timestamp
4. **Custom Fonts**: Upload custom comic fonts for text rendering
5. **Dynamic Generation**: Generate missing SFX on-demand if not in library
6. **SFX Packs**: Pre-built SFX libraries that can be imported into groups

## Implementation Priority

| Phase | Tasks |
|-------|-------|
| 1 | Group schema extension (SfxConfig) |
| 2 | SFX style reference generation |
| 3 | SFX generator with style reference |
| 4 | LLM validation pipeline |
| 5 | Background removal |
| 6 | Group CLI commands (sfx subcommand) |
| 7 | Storage/lookup service |
| 8 | Subtitle pipeline integration |
| 9 | Animations + polish |

