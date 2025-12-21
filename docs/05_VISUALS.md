# Scene Visuals Generation

## Overview

Scene images are generated **after** audio so that timing is already known. Each scene in the script produces one image that will later be animated with motion.

## Pipeline Position

```
Group → Script → Audio → [Scenes] → Animate → Export
                            ↓
                    Uses group style_id for consistency
```

## Input: Script Scene

Each scene has a `visual_prompt` that may contain character/location references:

```yaml
scenes:
  - id: 3
    location: "blue_moon_lounge"
    character: "jack_malone"
    text: "Politicians don't vanish, Miss Cross."
    visual_prompt: "{jack_malone} in a shadowed booth, Venetian blind shadows casting
      prison bars across his weathered face. He taps his cigarette exactly three times."
```

References like `{jack_malone}` are expanded to full visual descriptions from `group.yaml`.

## Prompt Expansion

### Character References

`{character_id}` → character's `visual_prompt` from group:

```python
# Before expansion
"{jack_malone} in a shadowed booth"

# After expansion
"Weathered man in his forties wearing battered fedora and rumpled trench coat.
Tired eyes with deep circles, perpetual five o'clock shadow. Cigarette smoke
curling around gaunt face. Rain-soaked and world-weary. in a shadowed booth"
```

### Location Context

The scene's `location` field provides context but isn't directly substituted. The `visual_prompt` should describe the full scene.

### Art Direction Suffix

Group's `art_direction` is appended to every prompt:

```python
prompt = expanded_visual_prompt + ", " + group.style.art_direction
# "... in a shadowed booth, dark noir comic, high contrast, dramatic shadows"
```

## Style Consistency

Each scene uses the most appropriate style reference:

1. **Main character scenes**: Use the character's portrait image (e.g., `jack_malone.png`)
2. **Narrator scenes**: Fall back to `character_style.png`
3. **Guest character scenes**: Fall back to `character_style.png`

```python
def get_style_image(group, character_id):
    # Check if character has a reference image
    for char in group.characters:
        if char.id == character_id and char.image:
            return char.image
    # Fall back to general style
    return "character_style.png"

for scene in script.scenes:
    style_id = recraft.create_style(group_path / get_style_image(group, scene.character))
    prompt = expand_prompt(scene.visual_prompt, group)
    image = recraft.generate(prompt, style_id=style_id)
```

This ensures better character consistency when a main character is featured.

## Recraft API Usage

### Image Generation Request

```python
request = ImageGenerationRequest(
    prompt=expanded_prompt,
    style_id=style_id,          # From character_style.png
    size="1024x1820",           # 9:16 vertical
    model="recraftv3",
    no_text=True,               # Prevent text in image
    negative_prompt="text, words, letters, watermark, signature",
)
```

### Negative Prompts

Scene images should avoid:
- Text, words, letters, signs
- Watermarks, signatures
- UI elements

```python
SCENE_NEGATIVE_PROMPT = "text, words, letters, watermark, signature, UI, frame"
```

## Output Structure

```
output/shadows_of_angels/01_the_singers_lie/
├── script.yaml
├── audio/
│   └── ...
└── scenes/
    ├── scene_001.png
    ├── scene_002.png
    ├── scene_003.png
    └── ...
```

No manifest needed:
- **File names**: Derived from scene ID (`scene_{id:03d}.png`)
- **Completion check**: File existence

## CLI Commands

```bash
# Generate all scene images
uv run cartoon scenes generate --project shadows_of_angels --episode 1

# Regenerate single scene
uv run cartoon scenes generate --project shadows_of_angels --episode 1 --scene 3

# Standalone project
uv run cartoon scenes generate --project the_midnight_caller
```

## Module Structure

```
cartoon_genai/scenes/
├── __init__.py
├── constants.py        # SCENES_DIR, file patterns, negative prompts
├── service.py          # generate_scenes, generate_scene_image, expand_prompt
└── prompt.py           # Prompt expansion logic
```

## Service Functions

```python
# cartoon_genai/scenes/service.py

def expand_prompt(
    visual_prompt: str,
    group: Group,
    guests: list[GuestCharacter] | None = None,
) -> str:
    """Expand {character_id} references to full visual descriptions."""

def generate_scene_image(
    scene: ScriptScene,
    group: Group,
    style_id: str,
    scenes_dir: Path,
) -> Path:
    """Generate image for a single scene."""

def generate_episode_scenes(
    project_id: str,
    episode_num: int,
    scene_id: int | None = None,
) -> None:
    """Generate images for all scenes in an episode."""
```

## Prompt Expansion Logic

```python
import re

def expand_prompt(
    visual_prompt: str,
    group: Group,
    guests: list[GuestCharacter] | None = None,
) -> str:
    # Find all {character_id} patterns
    pattern = r"\{(\w+)\}"
    
    def replace_ref(match: re.Match) -> str:
        char_id = match.group(1)
        
        # Check main characters
        for char in group.characters:
            if char.id == char_id:
                return char.visual_prompt
        
        # Check guests
        if guests:
            for guest in guests:
                if guest.id == char_id:
                    return guest.visual_prompt
        
        # Not found - return original
        return match.group(0)
    
    expanded = re.sub(pattern, replace_ref, visual_prompt)
    
    # Append art direction
    return f"{expanded}, {group.style.art_direction}"
```

## Scene Generation Flow

```
1. Load project and group
2. Load script for episode
3. Load series plan (for guest characters)
4. Create style_id from character_style.png
5. For each scene:
   a. Expand visual_prompt (substitute character references)
   b. Append art_direction
   c. Generate image with Recraft (using style_id)
   d. Save to scenes/ folder
```

## Error Handling

| Error | Handling |
|-------|----------|
| Character not found | Warning + keep original `{id}` in prompt |
| Recraft API failure | Retry 3x, then fail |
| Style creation failure | Fail with clear error |

## Guest Characters

Guest characters from series plan are also available for expansion:

```yaml
# series.yaml
guest_characters:
  - id: eddie_the_rat
    visual_prompt: "A wiry, nervous man in his fifties with darting eyes..."
```

Script can reference them:
```yaml
visual_prompt: "{eddie_the_rat} emerges from an alley shadow"
```

## Image Specifications

| Property | Value |
|----------|-------|
| Size | 1024x1820 (9:16 vertical) |
| Format | PNG |
| Model | recraftv3 |
| Style | From character_style.png |
| No text | Enabled |

## Dependencies

- `cartoon_genai.commons.recraft` — Recraft API client
- `cartoon_genai.groups` — Load group and style
- `cartoon_genai.project` — Load series plan for guests
- `cartoon_genai.script` — Load script

## Example: Full Scene Generation

```python
# Input scene
scene = ScriptScene(
    id=3,
    location="blue_moon_lounge",
    character="jack_malone",
    text="Politicians don't vanish, Miss Cross.",
    visual_prompt="{jack_malone} in a shadowed booth, Venetian blind shadows...",
    motion_prompt="Close-up on Jack's face...",
    audio_prompt="Match strike, cigarette paper crackling...",
    transition="cut",
)

# Expanded prompt
expanded = """Weathered man in his forties wearing battered fedora and rumpled 
trench coat. Tired eyes with deep circles, perpetual five o'clock shadow. 
Cigarette smoke curling around gaunt face. Rain-soaked and world-weary. 
in a shadowed booth, Venetian blind shadows..., dark noir comic, high contrast, 
dramatic shadows"""

# Generated image saved as: scenes/scene_003.png
```

