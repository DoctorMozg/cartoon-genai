# Cartoon GenAI Service — Design Document

## 1. Overview

A Python service for automated generation of short-form animated content (50-90 seconds) in "motion comic" style. Target platforms: TikTok, Instagram Reels, YouTube Shorts (9:16 vertical format).

## 2. Core Concept

**Goal:** Fully automated content generation pipeline where user provides only initial idea/prompt, and service produces ready-to-publish video with:

- Generated visuals (comic-style frames)
- Character dialogue with speech synthesis
- Simple animation effects (Ken Burns zoom/pan)

**Key Principle:** References (characters, locations, style) are self-contained assets that can be reused across multiple projects/episodes.

## 3. Architecture

### 3.1 Cloud-First Approach

All AI generation handled via cloud APIs for the prototype:

- Simplifies deployment (no GPU required)
- Faster iteration on pipeline logic
- Easy provider switching later

### 3.2 Chosen Providers (Prototype)

| Type | Provider | Purpose |
|------|----------|---------|
| LLM | Anthropic Claude | Script generation (YAML) |
| Image | Recraft V3 | Reference & scene generation |
| Video | Runway Gen-3 | Image-to-video animation |
| TTS | ElevenLabs | Character voice synthesis |

## 4. Pipeline Stages

```
┌──────────────┐   ┌─────────────┐   ┌─────────────┐
│ 1. Group     │ → │  2. Script  │ → │  3. Audio   │
│ (Claude+RC)  │   │  (Claude)   │   │ (ElevenLabs)│
└──────────────┘   └─────────────┘   └─────────────┘
                                            ↓
┌──────────────┐   ┌─────────────┐   ┌─────────────┐
│   6. Export  │ ← │ 5. Animate  │ ← │  4. Scenes  │
│   (FFmpeg)   │   │  (Runway)   │   │  (Recraft)  │
└──────────────┘   └─────────────┘   └─────────────┘
```

Audio is generated before scenes so that exact timing is known for animation. Each stage is independent, produces artifacts + metadata, and can be run via CLI. On API failure, the stage fails and user can re-run it.

| Stage | CLI Command | Input | Output |
|-------|-------------|-------|--------|
| Group | `cartoon group create` | prompt | group.yaml + images |
| Group | `cartoon group regenerate` | group + entity | updated image |
| Script | `cartoon script generate` | group + prompt | script.yaml |
| Audio | `cartoon audio generate` | script | audio.yaml + wav files |
| Scenes | `cartoon scenes generate` | script | scenes.yaml + images |
| Animate | `cartoon animate generate` | scenes + audio | clips.yaml + mp4 clips |
| Export | `cartoon export` | all artifacts | final.mp4 |

## 5. CLI Interface

### 5.1 Commands

```bash
# Group management
cartoon group create --prompt prompts/noir_universe.txt
cartoon group list
cartoon group show noir_detective
cartoon group regenerate --group noir_detective --entity detective
cartoon group regenerate --group noir_detective --entity character_style
cartoon group regenerate --group noir_detective --entity location_style

# Script generation
cartoon script generate --group noir_detective --prompt prompts/episode1.txt
cartoon script generate --project my_episode  # continue existing

# Audio generation (before scenes - determines timing)
cartoon audio generate --project my_episode
cartoon audio generate --project my_episode --scene 2  # regenerate one

# Scene generation
cartoon scenes generate --project my_episode
cartoon scenes generate --project my_episode --scene 3  # regenerate one

# Animation
cartoon animate generate --project my_episode

# Export
cartoon export --project my_episode
cartoon export --project my_episode --format mp4 --resolution 1080x1920

# Full pipeline
cartoon run --group noir_detective --prompt prompts/episode1.txt
```

All prompts are passed via `.txt` files for easier editing and version control.

### 5.2 Agent System (PydanticAI + Jinja2)

Each generation stage uses an **agent** with layered prompts:

```
┌─────────────────────────────────────┐
│  System Prompt (Jinja2 template)    │  ← Expert knowledge, rules
├─────────────────────────────────────┤
│  Context (group, references, etc.)  │  ← Dynamic data injection
├─────────────────────────────────────┤
│  User Prompt (from .txt file)       │  ← User's creative input
└─────────────────────────────────────┘
```

**Template structure:**

```text
/prompts
├── /agents                    # System prompt templates
│   ├── script_agent.j2        # Dramaturgy, story structure
│   ├── group_agent.j2         # Character design principles
│   └── scene_agent.j2         # Visual composition rules
└── /user                      # User prompt files
    ├── noir_universe.txt
    └── episode1.txt
```

**Example: script_agent.j2**

```jinja2
You are an expert screenplay writer for motion comics.

## Dramaturgy Rules
- Three-act structure within 60 seconds
- Hook in first 3 seconds
- Emotional peak at 70% mark
- Clear resolution or cliffhanger

## Story Principles
- Show, don't tell
- Each scene must advance plot or reveal character
- One character speaks per scene (max 5 seconds of dialogue)
- Dialogue should be punchy, under 10 words

## Available Characters
{% for char in group.characters %}
- {{ char.name }}: {{ char.description }}
{% endfor %}

## Available Locations
{% for loc in group.locations %}
- {{ loc.name }}: {{ loc.description }}
{% endfor %}

## Style
{{ group.style.art_direction }}

Generate a script in YAML format following the schema.
```

**PydanticAI integration:**

- Agents defined with typed inputs/outputs (Pydantic models)
- Structured output validation
- Automatic retry on validation failure
- Tool use for reference lookups

### 5.4 Artifact Structure

Each stage produces a YAML manifest + files. Manifests reference files and contain metadata for next stages.

```
/output/my_episode/
├── project.yaml          # Project settings
├── script.yaml           # Stage 2 output
├── audio/
│   ├── audio.yaml        # Stage 3 manifest
│   ├── scene_001.wav           # mixed audio
│   ├── scene_001_dialogue.wav  # TTS only
│   ├── scene_001_sfx.wav       # SFX only
│   └── ...
├── scenes/
│   ├── scenes.yaml       # Stage 4 manifest
│   ├── scene_001.png
│   └── ...
├── clips/
│   ├── clips.yaml        # Stage 5 manifest
│   ├── scene_001.mp4
│   └── ...
└── final.mp4             # Stage 6 output
```

### 5.5 Artifact Manifests

**project.yaml:**

```yaml
name: "my_episode"
group: "noir_detective"
created_at: "2025-01-15T10:25:00Z"

output:
  resolution: [1080, 1920]
  fps: 30
  format: "mp4"

audio:
  sample_rate: 44100
  channels: 2
```

Created when project starts, referenced by all stages for consistent settings.

**scenes.yaml:**

```yaml
project: "my_episode"
stage: "scenes"
created_at: "2025-01-15T10:30:00Z"
source_script: "script.yaml"

scenes:
  - id: 1
    prompt_used: "young man in trench coat standing on rooftop..."

  - id: 2
    prompt_used: "detective and femme_fatale facing each other..."
```

File naming convention: `scene_{id:03d}.png` (e.g., `scene_001.png`)

**audio.yaml:**

```yaml
project: "my_episode"
stage: "audio"
created_at: "2025-01-15T10:35:00Z"
source_script: "script.yaml"

audio:
  - scene_id: 1
    duration_sec: 4.5

  - scene_id: 2
    duration_sec: 3.2
```

File naming convention:

- Mixed: `scene_{id:03d}.wav`
- Dialogue: `scene_{id:03d}_dialogue.wav`
- SFX: `scene_{id:03d}_sfx.wav`

**clips.yaml:**

```yaml
project: "my_episode"
stage: "clips"
created_at: "2025-01-15T10:40:00Z"
source_scenes: "scenes/scenes.yaml"
source_audio: "audio/audio.yaml"

clips:
  - scene_id: 1
    duration_sec: 5.0
    runway_job_id: "job_abc123"
```

File naming convention: `scene_{id:03d}.mp4`

## 6. Reference System

### 6.1 Reference Types

| Type | Content | Usage |
|------|---------|-------|
| Character | Visual description, signature trait, want/need, reference image, voice ID | Scene prompts, TTS, narrative arc |
| Location | Setting description, reference image | Background consistency |
| Style | Art direction, color palette, style reference images | Unified visual style |

### 6.2 Reference Library

Persistent storage organized by **groups** (universe/series):

- Each group contains all its assets together (characters, locations, style)
- Scripts specify which group to use
- Groups are self-contained and portable
- Enables multiple series with distinct universes

### 6.3 Reference Workflow

**Create new group:**

```text
User prompt → Claude generates GroupSpec → Recraft generates style images →
Recraft generates character/location images with style → Save to library
```

**Reuse existing:**

```text
Script generation receives available references → LLM writes script using known characters
```

### 6.4 Unified Style System

All images in a group share a unified visual style:

1. **Character Style First**: `character_style.png` generated from neutral portrait prompt
2. **Location Style Derived**: `location_style.png` generated using character style as reference
3. **All Images Inherit Style**: Characters and locations use the same style_id

```text
character_style_id = recraft.create_style(character_style.png)
location_style.png = recraft.generate(location_prompt, style_id=character_style_id)
character.png = recraft.generate(char_prompt, style_id=character_style_id)
location.png = recraft.generate(loc_prompt, style_id=character_style_id)
```

**Style reference prompts must be neutral:**
- Character: "Neutral portrait with VISIBLE FACE. Lighting technique, rendering style. NO specific costume or character type."
- Location: "Generic environment mood. Atmosphere, lighting, textures. NO specific landmarks."

### 6.5 Image Generation Details

**Character images:**
- Prompt suffix: `"plain dark background, portrait"`
- Negative prompt: `"background, scenery, environment, landscape, room"`
- Result: Clean portraits for compositing

**Location images:**
- Prompt suffix: `"empty scene, no people, uninhabited"`
- Negative prompt: `"people, person, human, figure, text, words, letters, signs"`
- Result: Empty backgrounds without text or people

## 7. Key Components

### 7.1 Group Manager

- Group creation from user prompt via Claude agent
- Unified style generation (character_style → location_style)
- Character/location image generation with style reference
- Entity regeneration without modifying group.yaml
- Library persistence (YAML + images)

### 7.2 Narrative Engine

- Receives available references as context
- Generates YAML script using known characters/locations
- Can request new references if needed
- Pydantic validation with self-correction loop

### 7.3 Scene Generator

- Expands character/location IDs in visual_prompt with full descriptions from group
- Appends group's `art_direction` to all prompts
- Uses unified style_id from character_style.png for consistency
- Recraft V3 API with negative prompts (no text, no people in backgrounds)

### 7.4 Audio Engine

- TTS: Maps characters to ElevenLabs voice IDs (including narrator)
- SFX: Generates ambient audio from `audio_prompt` (ElevenLabs Sound Effects)
- Mixes dialogue + SFX per scene
- Returns actual duration for animation timing

### 7.5 Animator

- Image-to-video via Runway Gen-3 API
- Uses motion_prompt from script for camera/character movement
- Async job handling (polling for completion)
- Per-scene clip generation

### 7.6 Exporter

- Syncs audio with video clips
- Combines clips into timeline
- Adds transitions between scenes
- Final encoding (FFmpeg)

## 8. Data Structures

### 8.1 Group Structure

```yaml
# library/noir_detective/group.yaml
id: "noir_detective"
name: "Noir Detective Series"
mode: "serial"  # serial | standalone
central_question: "Who killed Senator Morrison?"

theme:
  question: "Can good people survive corrupt systems?"
  answer: "Only by accepting partial complicity"

pov:
  character_id: "detective"
  mode: "limited"  # limited | omniscient
  dramatic_irony:
    - "The informant is being followed"
    - "Captain knows more than he admits"

backstory:
  setting: "Los Angeles, California"
  era: "1947, post-war America"
  tone: "Cynical, moody, morally ambiguous"
  premise: "A down-on-his-luck private eye navigates the seedy underbelly of LA."

style:
  art_direction: "dark noir comic, high contrast, dramatic shadows"
  color_palette: "muted blues, deep blacks, yellow accents"
  character_reference: "Close-up portrait, Rembrandt lighting, comic noir style"
  location_reference: "Wet urban interior, volumetric light, noir atmosphere"
  character_style_image: "character_style.png"
  location_style_image: "location_style.png"

characters:
  - id: "detective"
    name: "Max"
    description: "Young man, 25yo, short black hair, trench coat"
    visual_prompt: "young man, short black hair, worn trench coat, noir style"
    signature: "Lights cigarette when lying"
    want: "Solve the case, prove his worth"
    need: "Accept that justice isn't clean"
    voice_id: "elevenlabs_voice_xyz"
    image: "detective.png"

  - id: "femme_fatale"
    name: "Clara"
    description: "Mysterious woman, red lipstick, elegant dress"
    visual_prompt: "mysterious woman, red lips, black elegant dress, noir style"
    signature: "Never makes eye contact when telling truth"
    want: "Protect her secret"
    need: "Trust someone completely"
    voice_id: "elevenlabs_voice_abc"
    image: "femme_fatale.png"

narrator:
  voice_id: "elevenlabs_voice_narrator"

locations:
  - id: "city_night"
    name: "Night City"
    description: "Rain-soaked streets, neon signs, fog"
    visual_prompt: "noir city street, rain, neon reflections, fog, night"
    image: "city_night.png"

motifs:
  verbal:
    - "This city never sleeps"
    - "Everyone has a price"
  visual:
    - "Rain on window (isolation)"
    - "Shadows through blinds (hidden truth)"
```

**Plot Engine fields:**
- `mode`: Serial (cliffhangers) or standalone (complete arc)
- `central_question`: The driving plot question
- `theme`: What the story explores and its perspective
- `pov`: Whose perspective, what audience knows that character doesn't
- `signature`: Instant recognition trait for each character
- `want/need`: Character transformation engine (must conflict!)
- `motifs`: Recurring verbal/visual elements

### 8.2 Script (uses group)

```yaml
title: "Episode 1"
group: "noir_detective"
scenes:
  - id: 1
    location: "city_night"
    character: "narrator"
    text: "The city had a way of swallowing people whole."
    visual_prompt: "city_night skyline, rain, moody atmosphere"
    motion_prompt: "slow pan across cityscape"
    audio_prompt: "rain falling on pavement, distant thunder, city traffic below"
    transition: "fade"

  - id: 2
    location: "city_night"
    character: "detective"
    text: "This city never sleeps..."
    visual_prompt: "detective standing on rooftop, city_night, dramatic angle"
    motion_prompt: "slow zoom in, coat slightly moving in wind, city lights flickering"
    audio_prompt: "wind howling, distant sirens"
    transition: "fade"

  - id: 3
    location: "city_night"
    character: "femme_fatale"
    text: "You're in over your head, detective."
    visual_prompt: "detective and femme_fatale facing each other, tense mood"
    motion_prompt: "subtle camera pan left to right, characters breathing slightly"
    audio_prompt: "tense ambient music, rain dripping, distant police siren"
    transition: "cut"
```

**Scene constraints:**

- One voice per scene (character or narrator)
- Dialogue max 5 seconds (enforced in agent prompt)
- Character/location IDs in `visual_prompt` are expanded to full descriptions
- Narrator scenes: voice-over without on-screen speaker

**Prompt types:**

- `visual_prompt` — Scene image generation (Recraft), references expanded
- `motion_prompt` — Camera/character animation (Runway)
- `audio_prompt` — Ambient sounds/SFX (ElevenLabs Sound Effects)
- `transition` — Transition to next scene: `cut`, `fade`, `dissolve`

## 9. Project Structure

```
/cartoon-genai
├── /prompts                    # Prompt system
│   ├── /agents                 # Jinja2 system templates
│   │   ├── script_agent.j2
│   │   ├── group_agent.j2
│   │   └── scene_agent.j2
│   └── /user                   # User prompt files
│       └── *.txt
├── /library                    # Reference groups
│   ├── /noir_detective
│   │   ├── group.yaml          # Group manifest
│   │   ├── character_style.png # Master style reference
│   │   ├── location_style.png  # Derived from character_style
│   │   ├── detective.png       # Character images
│   │   ├── femme_fatale.png
│   │   └── city_night.png      # Location images
│   └── /space_adventure
│       ├── group.yaml
│       └── *.png
├── /output                     # Generated projects
│   └── /my_episode
│       ├── project.yaml        # Project settings
│       ├── prompt.txt          # Copy of user prompt
│       ├── script.yaml         # Stage 2: script
│       ├── /audio              # Stage 3: audio
│       │   ├── audio.yaml
│       │   └── *.wav
│       ├── /scenes             # Stage 4: images
│       │   ├── scenes.yaml
│       │   └── *.png
│       ├── /clips              # Stage 5: animated clips
│       │   ├── clips.yaml
│       │   └── *.mp4
│       └── final.mp4           # Stage 6: export
├── /cartoon_genai              # Main package
│   ├── cli/                    # CLI commands
│   ├── agents/                 # PydanticAI agent definitions
│   ├── templates/              # Jinja2 templates for prompts
│   ├── commons/                # Shared utilities and base classes
│   ├── groups/                 # Group manager
│   ├── script/                 # Narrative engine
│   ├── audio/                  # Audio engine
│   ├── scenes/                 # Scene generator
│   ├── animate/                # Animator
│   ├── export/                 # Final export
│   └── settings.py             # App configuration
└── config.yaml
```

## 10. Configuration

```yaml
providers:
  llm:
    provider: anthropic
    model: claude-4-5-opus-20250514
  image:
    provider: recraft
    model: recraftv3
  video:
    provider: runway
    model: gen3a_turbo
  tts:
    provider: elevenlabs
    model: eleven_multilingual_v2

paths:
  library: "./library"
  output: "./output"

output:
  format: mp4
  resolution: 1080x1920
  fps: 30
```

## 11. Requirements

- Python 3.13+
- UV — Package manager
- API keys: Anthropic, Recraft, Runway, ElevenLabs
- FFmpeg installed locally

**Key dependencies:**

- `pydantic-ai` — Agent framework with structured outputs
- `jinja2` — Template engine for system prompts
- `typer` — CLI framework
- `moviepy` — Video compositing
- `pillow` — Image processing

## 12. Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| Jinja2 + PydanticAI agents | Expert knowledge in templates; structured outputs |
| Prompts as .txt files | Version control; easy editing; reusable |
| CLI per stage | Debug/rerun individual stages; manual intervention |
| Artifact manifests | Each stage self-contained; easy to inspect/modify |
| Group-based library | All assets for a universe in one place; portable |
| References before script | LLM can write for known characters |
| Audio before scenes | Know exact timing before generating images/animation |
| One character per scene | Simplifies audio and visual composition |
| Max 5 sec dialogue | Keeps scenes punchy; fits Runway clip limits |
| Cloud-only for prototype | Faster dev; no GPU setup; focus on pipeline |
| Recraft V3 for images | Style references; character consistency; simple API |
| ElevenLabs for TTS | High quality voices |
| Runway for animation | Cloud image-to-video; subtle motion; no local GPU |
| Fail-fast on API errors | User can re-run failed stage; keeps code simple |
| Unified style system | Character style defines look; locations inherit it |
| Neutral style references | Prevents style bleeding specific character features |
| Plot Engine integration | Want/need/theme for richer narrative structure |

## 13. Next Steps

1. Set up project structure and CLI framework
2. Implement group manager (`cartoon group`)
3. Implement script generator (`cartoon script`)
4. Implement audio engine (`cartoon audio`)
5. Implement scene generator (`cartoon scenes`)
6. Implement animator (`cartoon animate`)
7. Implement exporter (`cartoon export`)
8. Add `cartoon run` for full pipeline
9. Integration testing
