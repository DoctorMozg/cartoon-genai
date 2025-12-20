# Group Generation — Implementation Plan

## 1. Overview

The Group is the foundation of the content pipeline. It defines a "universe" containing:

- Backstory (world lore, setting context)
- Style (art direction, color palette)
- Characters (visual + voice references)
- Locations (visual references)
- Narrator (voice reference)

Groups are reusable across multiple episodes/projects.

## 2. CLI Commands

```bash
cartoon group create --name noir_detective --prompt prompts/noir_universe.txt
cartoon group list
cartoon group show noir_detective
```

| Command | Description |
|---------|-------------|
| `create` | Generate new group from user prompt |
| `list` | Show all available groups |
| `show` | Display group details |

## 3. Generation Flow

```
┌─────────────┐    ┌──────────────┐    ┌─────────────┐
│ User Prompt │ →  │ Claude Agent │ →  │ Group YAML  │
│   (.txt)    │    │ (parse+gen)  │    │ (metadata)  │
└─────────────┘    └──────────────┘    └─────────────┘
                          ↓
                   ┌──────────────┐    ┌─────────────┐
                   │  Recraft V3  │ →  │   Images    │
                   │ (per entity) │    │   (.png)    │
                   └──────────────┘    └─────────────┘
```

**Steps:**

1. Read user prompt from `.txt` file
2. Load `group_agent.j2` system prompt
3. Call Claude to generate group structure (YAML)
4. Validate output with Pydantic model
5. For each character: generate reference image via Recraft
6. For each location: generate reference image via Recraft
7. Save `group.yaml` + images to `library/{group_name}/`

## 4. Data Models

### GroupInput (from LLM)

```python
class Backstory(BaseModel):
    setting: str
    era: str
    tone: str
    premise: str

class Style(BaseModel):
    art_direction: str
    color_palette: str

class Character(BaseModel):
    id: str
    name: str
    description: str
    visual_prompt: str

class Location(BaseModel):
    id: str
    name: str
    description: str
    visual_prompt: str

class Narrator(BaseModel):
    voice_id: str | None = None

class GroupSpec(BaseModel):
    id: str
    name: str
    backstory: Backstory
    style: Style
    characters: list[Character]
    locations: list[Location]
    narrator: Narrator | None = None
```

### GroupOutput (saved to disk)

Same as `GroupSpec` but characters/locations have additional fields:

- `voice_id: str` — assigned after creation (manual or auto-matched)
- `image: str` — filename of generated reference image

## 5. File Structure

```text
/library/noir_detective/
├── group.yaml
├── detective.png
├── femme_fatale.png
└── city_night.png
```

Image naming: `{entity_id}.png`

## 6. Agent Prompt (group_agent.j2)

```jinja2
You are an expert character and world designer for motion comics.

## Design Principles
- Characters must be visually distinct and memorable
- Descriptions should focus on consistent, recognizable features
- Visual prompts should be detailed enough for image generation
- Art direction should define a cohesive visual style

## Output Format
Generate a YAML structure with:
- id: snake_case identifier
- name: Display name for the group
- backstory: setting, era, tone, premise (world context for script generation)
- style: art_direction and color_palette
- characters: list with id, name, description, visual_prompt
- locations: list with id, name, description, visual_prompt
- narrator: optional, set voice_id to null (assigned later)

## Constraints
- Character IDs must be unique snake_case
- Location IDs must be unique snake_case
- Visual prompts should NOT include character names, only descriptions
- Keep descriptions under 50 words
- Keep visual_prompts under 30 words

Generate based on the user's creative vision.
```

## 7. Dependencies

| Package | Purpose |
|---------|---------|
| `pydantic-ai` | Agent framework, structured output |
| `pydantic` | Data validation models |
| `jinja2` | System prompt templates |
| `httpx` | Recraft API calls |
| `pyyaml` | YAML serialization |
| `typer` | CLI framework |

## 8. External APIs

### Anthropic Claude

- Model: `claude-opus-4-5-20251101`
- Used for: Generating group structure from user prompt
- Output: Structured YAML via PydanticAI

### Recraft V3

- Endpoint: `https://external.api.recraft.ai/v1/images/generations`
- Used for: Generating character/location reference images
- Parameters:
  - `prompt`: visual_prompt + style.art_direction
  - `style`: `realistic_image` or `digital_illustration`
  - `size`: `1080x1920` (square for references)

## 9. Module Structure

```text
/cartoon_genai/
├── groups/
│   ├── __init__.py
│   ├── models.py      # Pydantic models
│   ├── generator.py   # Image generation logic
│   └── storage.py     # Save/load from library
├── agents/
│   ├── __init__.py
│   └── group_agent.py # PydanticAI agent for group generation
├── templates/
│   ├── __init__.py    # Jinja2 template loader
│   └── group.j2       # Group generation prompt template
├── commons/
│   ├── __init__.py
│   ├── anthropic.py   # Anthropic Claude client wrapper
│   └── recraft.py     # Recraft V3 client wrapper
├── cli/
│   ├── __init__.py
│   └── group.py       # Typer commands
└── settings.py        # App configuration
```

## 10. Implementation Steps

### Phase 1: Foundation

1. Create Pydantic models for Group/Character/Location
2. Implement YAML save/load for library storage
3. Implement basic CLI skeleton with Typer

### Phase 2: LLM Integration

4. Create `group_agent.j2` prompt template
5. Implement PydanticAI agent for group generation
6. Add Claude provider wrapper

### Phase 3: Image Generation

7. Implement Recraft provider wrapper
8. Add image generation for characters/locations
9. Save images to library folder

### Phase 4: CLI Completion

10. Implement `cartoon group create`
11. Implement `cartoon group list`
12. Implement `cartoon group show`

## 11. Voice ID Assignment

Voice IDs are NOT auto-generated. Options:

- Manual assignment after group creation (edit `group.yaml`)
- Future: voice matching based on character description
- For now: leave as `null`, assign before audio generation

## 12. Error Handling

- **LLM failure**: Fail with error message, user re-runs
- **Validation failure**: PydanticAI retries automatically (up to 3 times)
- **Recraft failure**: Fail with error, user can regenerate specific images later
- **File I/O**: Fail with clear error message

## 13. Configuration

From `config.yaml`:

```yaml
providers:
  llm:
    provider: anthropic
    model: claude-4-5-opus-20250514
  image:
    provider: recraft
    model: recraftv3
    style: digital_illustration

paths:
  library: "./library"
```

## 14. Example Usage

**Input prompt** (`prompts/noir_universe.txt`):

```
Create a noir detective universe set in 1940s Los Angeles.

Main character: A young private detective, cynical but has a heart of gold.
Supporting: A mysterious femme fatale with secrets.
Villain: A corrupt police captain.

Locations: Rainy city streets, smoky jazz bar, detective's shabby office.

Style: Dark, moody, high contrast like classic film noir.
```

**Output** (`library/noir_detective/group.yaml`):

```yaml
id: noir_detective
name: "Noir Detective - 1940s LA"

backstory:
  setting: "Los Angeles, California"
  era: "1947, post-war America"
  tone: "Cynical, moody, morally ambiguous"
  premise: "A down-on-his-luck private eye navigates the seedy underbelly of LA, where everyone has secrets and nobody can be trusted."

style:
  art_direction: "classic film noir, high contrast, dramatic shadows, rain-slicked streets"
  color_palette: "deep blacks, muted blues, amber highlights, smoky grays"

characters:
  - id: detective
    name: "Jack Marlowe"
    description: "Young private detective, 30s, weathered fedora, loose tie, cynical smirk"
    visual_prompt: "young man in fedora and trench coat, stubble, tired eyes, noir lighting"
    voice_id: null
    image: "detective.png"

  - id: femme_fatale
    name: "Vivian Cross"
    description: "Mysterious woman, elegant, red lipstick, knows more than she lets on"
    visual_prompt: "elegant woman, 1940s dress, red lips, cigarette holder, mysterious gaze"
    voice_id: null
    image: "femme_fatale.png"

  - id: captain
    name: "Captain Burke"
    description: "Corrupt police captain, overweight, sweaty, menacing smile"
    visual_prompt: "heavy-set man in police uniform, slicked hair, sinister expression"
    voice_id: null
    image: "captain.png"

narrator:
  voice_id: null

locations:
  - id: city_streets
    name: "Rainy City Streets"
    description: "Rain-soaked LA streets at night, neon signs reflecting in puddles"
    visual_prompt: "1940s city street, rain, neon signs, wet pavement, noir atmosphere"
    image: "city_streets.png"

  - id: jazz_bar
    name: "The Blue Note"
    description: "Smoky jazz bar, dim lighting, piano in corner, dangerous clientele"
    visual_prompt: "1940s jazz club interior, smoke, dim lights, piano, noir style"
    image: "jazz_bar.png"

  - id: office
    name: "Detective's Office"
    description: "Small shabby office, venetian blinds, cluttered desk, whiskey bottle"
    visual_prompt: "1940s detective office, venetian blinds, messy desk, dim lamp, noir"
    image: "office.png"
```
