# Scene Visuals Generation

## Overview

Scene images are generated **after** audio so that timing is already known. Each scene in the script produces one image that will later be animated with motion.

Uses **Leonardo.AI** for image generation with character and style consistency via ControlNets.

## Pipeline Position

```
Group → Script → Audio → [Scenes] → Animate → Export
                            ↓
                    Uses Leonardo.AI with character/style references
```

## Leonardo.AI Features Used

| Feature | Preprocessor ID | Purpose |
|---------|-----------------|---------|
| Character Reference | 133 | Consistent character faces/appearance |
| Style Reference | 67 | Consistent art style across scenes |
| Content Reference | 100 | Scene composition guidance |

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

## Reference Image Upload

Before generating scenes, style and character images must be uploaded to Leonardo.AI:

```python
async def upload_reference_image(image_path: Path) -> str:
    """Upload image and return init_image_id for use in controlnets."""
    # 1. Get presigned URL
    fields = await client.init_images.get_presigned_url(extension="png")

    # 2. Upload to S3
    await upload_to_s3(fields.url, image_path)

    # 3. Return the image ID
    return fields.id
```

### Reference Images per Group

```
groups/shadows_of_angels/
├── group.yaml
├── mood_style.png           # Base style reference (overall mood)
├── character_style.png      # Character-focused style reference
├── location_style.png       # Location-focused style reference
├── jack_malone.png          # Character portrait (character reference)
├── vera_cross.png           # Character portrait (character reference)
└── ...
```

### Style Image Hierarchy

| Image | Purpose | Used For |
|-------|---------|----------|
| `mood_style.png` | Overall art direction and mood | All scenes (base style) |
| `character_style.png` | Character-focused compositions | Scenes with main characters |
| `location_style.png` | Environment/setting style | Establishing shots, location-heavy scenes |

## Image Generation Request

```python
request = {
    "prompt": expanded_prompt,
    "modelId": "aa77f04e-3eec-4034-9c07-d0f619684628",  # Leonardo Kino XL
    "width": 832,
    "height": 1216,  # ~9:16 vertical
    "num_images": 1,
    "alchemy": True,
    "photoReal": False,  # From group.style.photo_real
    "negative_prompt": "text, words, letters, watermark, signature, UI",
    "controlnets": [
        {
            "initImageId": mood_style_id,  # or char_style_id/loc_style_id
            "initImageType": "UPLOADED",
            "preprocessorId": 67,  # Style Reference
            "strengthType": "High",
        },
        {
            "initImageId": character_image_id,  # Character portrait
            "initImageType": "UPLOADED",
            "preprocessorId": 133,  # Character Reference
            "strengthType": "Mid",
        },
    ],
}
```

## Style Consistency

The group's style images are uploaded once and cached. Style reference is selected based on scene type:

```python
# Upload style images once per group
mood_style_id = await upload_reference_image(group_path / "mood_style.png")
char_style_id = await upload_reference_image(group_path / "character_style.png")
loc_style_id = await upload_reference_image(group_path / "location_style.png")

def get_style_image_id(scene: ScriptScene, group: Group) -> str:
    # Character-focused scenes use character_style
    if scene.character and scene.character != "narrator":
        return char_style_id
    # Location-only scenes use location_style
    if scene.location and not scene.character:
        return loc_style_id
    # Default to mood_style
    return mood_style_id

# Use in every generation
controlnets.append({
    "initImageId": get_style_image_id(scene, group),
    "initImageType": "UPLOADED",
    "preprocessorId": 67,  # Style Reference
    "strengthType": "High",
})
```

## Character Consistency

Each main character has a reference image. When a character appears in a scene, their reference is added:

```python
def get_character_controlnet(group: Group, character_id: str) -> dict | None:
    for char in group.characters:
        if char.id == character_id and char.image_id:
            return {
                "initImageId": char.image_id,
                "initImageType": "UPLOADED",
                "preprocessorId": 133,  # Character Reference
                "strengthType": "Mid",
            }
    return None

# Add to controlnets if character has reference
if char_controlnet := get_character_controlnet(group, scene.character):
    controlnets.append(char_controlnet)
```

### Character Reference Priority

1. **Main character scenes**: Use character's uploaded reference image
2. **Guest character scenes**: No character reference (style only)
3. **Narrator scenes**: No character reference (style only)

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

### Art Direction Suffix

Group's `art_direction` is appended to every prompt:

```python
prompt = expanded_visual_prompt + ", " + group.style.art_direction
# "... in a shadowed booth, dark noir comic, high contrast, dramatic shadows"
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

## Generation Flow

```
1. Load project and group
2. Upload style reference image (once per group)
3. Upload character reference images (once per character)
4. Cache image IDs in group manifest
5. For each scene:
   a. Expand visual_prompt (substitute character references)
   b. Append art_direction
   c. Build controlnets array (style + character if applicable)
   d. Generate image via Leonardo.AI
   e. Poll for completion
   f. Validate image with Scene Validator agent
   g. If validation fails, regenerate (up to 4 attempts)
   h. Select best image and save to scenes/ folder
```

## Scene Validation

Generated images are validated using Claude Haiku to ensure they match the visual prompt. This catches common issues like:
- Dead/unconscious person shown as alive/moving
- Wrong character pose or action
- Missing key visual elements

### Validation Flow

```
Generate Image (Leonardo)
        ↓
   Validate (Haiku)  ←─── "Does image match prompt?"
        ↓
   Score: HIGH/VERY_HIGH? ─── Yes ──→ Save & Continue
        │
       No (retry ≤ 4)
        ↓
   Use suggested prompt modification
        ↓
   Regenerate with modified prompt
        ↓
   (After 4 attempts: select best scored image)
```

### Match Scores

| Score | Meaning | Action |
|-------|---------|--------|
| VERY_HIGH | Excellent match, all elements present | Accept |
| HIGH | Good match with minor imperfections | Accept |
| MEDIUM | Mostly correct but noticeable issues | Regenerate |
| LOW | Right subject but wrong action/pose | Regenerate |
| VERY_LOW | Completely wrong subject | Regenerate |

### Prompt Suggestions

When validation fails, the agent suggests prompt modifications:

```python
# Original prompt that produced wrong result
"A dead body lying in the tunnel"

# Agent suggestion after seeing crawling figure
"A lifeless corpse lying completely still and motionless in the tunnel,
 no movement, body flat on ground"
```

### Configuration

```python
# settings.py
anthropic_validation_model: str = "claude-haiku-4-5-20251001"

# scenes/validator.py
MAX_VALIDATION_RETRIES = 4
```

### Cost Estimate

| Component | Cost per scene | For 15 scenes (worst case) |
|-----------|----------------|----------------------------|
| Haiku validation | ~$0.001 | ~$0.06 (4 retries × 15) |
| Leonardo generation | ~8 credits | ~480 credits (4 retries × 15) |

## Async Generation

Leonardo.AI generation is async - must poll for completion:

```python
async def generate_scene_image(prompt: str, controlnets: list) -> bytes:
    # 1. Create generation
    gen = await client.images.create_generation(
        prompt=prompt,
        modelId=MODEL_ID,
        width=576,
        height=1024,
        controlnets=controlnets,
    )
    generation_id = gen.sd_generation_job.generation_id

    # 2. Poll until complete
    while True:
        result = await client.images.get_generation(generation_id)
        if result.generations_by_pk.status == "COMPLETE":
            break
        await asyncio.sleep(2)

    # 3. Download image
    image_url = result.generations_by_pk.generated_images[0].url
    return await download_image(image_url)
```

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
├── constants.py        # Model IDs, preprocessor IDs, dimensions
├── service.py          # generate_scenes, generate_scene_image
├── prompt.py           # Prompt expansion logic
└── validator.py        # Scene validation with retry logic

cartoon_genai/agents/
└── scene_validator_agent.py  # Haiku-based image validation agent

cartoon_genai/templates/files/
└── scene_validator.j2        # Validation prompt template
```

## Constants

```python
# cartoon_genai/scenes/constants.py

MODEL_ID = "aa77f04e-3eec-4034-9c07-d0f619684628"  # Leonardo Diffusion XL

# ControlNet Preprocessor IDs
STYLE_REFERENCE_ID = 67
CHARACTER_REFERENCE_ID = 133
CONTENT_REFERENCE_ID = 100

# Image dimensions (9:16 vertical)
WIDTH = 576
HEIGHT = 1024

# Strength settings
STYLE_STRENGTH = "High"
CHARACTER_STRENGTH = "Mid"

NEGATIVE_PROMPT = "text, words, letters, watermark, signature, UI, frame"
```

## Error Handling

| Error | Handling |
|-------|----------|
| Character not found | Warning + keep original `{id}` in prompt |
| Leonardo API failure | Retry 3x with exponential backoff |
| Generation timeout | Fail after 5 minutes polling |
| Rate limit (429) | Exponential backoff |

## Guest Characters

Guest characters from series plan are available for prompt expansion but don't have reference images:

```yaml
# series.yaml
guest_characters:
  - id: eddie_the_rat
    visual_prompt: "A wiry, nervous man in his fifties with darting eyes..."
```

Script can reference them (style reference only, no character reference):
```yaml
visual_prompt: "{eddie_the_rat} emerges from an alley shadow"
```

## Image Specifications

| Property | Value |
|----------|-------|
| Size | 832x1216 (~9:16 vertical) |
| Format | PNG |
| Model | Leonardo Kino XL (default) |
| Alchemy | Enabled |
| Style Reference | From mood/character/location style |
| Character Reference | From character portrait (when available) |

## API Costs

Leonardo.AI uses credits per generation. Monitor usage:

| Feature | Credits |
|---------|---------|
| Base generation | ~4-8 credits |
| With Alchemy | +2 credits |
| ControlNets | Included |

## Dependencies

- `httpx` — HTTP client for Leonardo.AI API
- `cartoon_genai.groups` — Load group and character data
- `cartoon_genai.project` — Load series plan for guests
- `cartoon_genai.script` — Load script

## Environment Variables

```bash
LEONARDO_API_KEY=your_api_key_here
ANTHROPIC_API_KEY=your_api_key_here  # For scene validation
```
