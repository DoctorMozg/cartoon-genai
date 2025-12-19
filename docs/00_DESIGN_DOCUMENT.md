# Cartoon GenAI Service — Design Document

## 1. Overview

A Python service for automated generation of short-form animated content (50-90 seconds) in "motion comic" style. Target platforms: TikTok, Instagram Reels, YouTube Shorts (9:16 vertical format).

## 2. Core Concept

**Goal:** Fully automated content generation pipeline where user provides only initial idea/prompt, and service produces ready-to-publish video with:

- Generated visuals (comic-style frames)
- Character dialogue with speech synthesis
- Speech bubbles with dynamic placement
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
│ 1. Group     │ → │  2. Script  │ → │  3. Scenes  │
│ (Claude+RC)  │   │  (Claude)   │   │ (Recraft)   │
└──────────────┘   └─────────────┘   └─────────────┘
        ↓                                   ↓
┌──────────────┐   ┌─────────────┐   ┌─────────────┐
│   4. Audio   │ → │ 5. Animate  │ → │ 6. Export   │
│ (ElevenLabs) │   │  (Runway)   │   │  (FFmpeg)   │
└──────────────┘   └─────────────┘   └─────────────┘
```

Each stage is independent, produces artifacts + metadata, and can be run via CLI.

| Stage | CLI Command | Input | Output |
|-------|-------------|-------|--------|
| Group | `cartoon group create` | prompt | group.yaml + images |
| Script | `cartoon script generate` | group + prompt | script.yaml |
| Scenes | `cartoon scenes generate` | script | scenes.yaml + images |
| Audio | `cartoon audio generate` | script | audio.yaml + wav files |
| Animate | `cartoon animate generate` | scenes | clips.yaml + mp4 clips |
| Export | `cartoon export` | all artifacts | final.mp4 |

## 5. CLI Interface

### 5.1 Commands

```bash
# Group management
cartoon group create --name noir_detective --prompt prompts/noir_universe.txt
cartoon group list
cartoon group show noir_detective

# Script generation
cartoon script generate --group noir_detective --prompt prompts/episode1.txt
cartoon script generate --project my_episode  # continue existing

# Scene generation
cartoon scenes generate --project my_episode
cartoon scenes generate --project my_episode --scene 3  # regenerate one

# Audio generation  
cartoon audio generate --project my_episode
cartoon audio generate --project my_episode --scene 2  # regenerate one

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
- Dialogue should be punchy, under 5 words per bubble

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
├── script.yaml           # Stage 2 output
├── scenes/
│   ├── scenes.yaml       # Stage 3 manifest
│   ├── scene_001.png
│   ├── scene_002.png
│   └── ...
├── audio/
│   ├── audio.yaml        # Stage 4 manifest  
│   ├── scene_001.wav
│   ├── scene_002.wav
│   └── ...
├── clips/
│   ├── clips.yaml        # Stage 5 manifest
│   ├── scene_001.mp4
│   ├── scene_002.mp4
│   └── ...
└── final.mp4             # Stage 6 output
```

### 5.5 Artifact Manifests

**scenes.yaml:**

```yaml
project: "my_episode"
stage: "scenes"
created_at: "2025-01-15T10:30:00Z"
source_script: "script.yaml"

scenes:
  - id: 1
    image: "scene_001.png"
    prompt_used: "young man in trench coat standing on rooftop..."
    resolution: [1080, 1920]
    
  - id: 2
    image: "scene_002.png"
    prompt_used: "..."
    resolution: [1080, 1920]
```

**audio.yaml:**

```yaml
project: "my_episode"
stage: "audio"
created_at: "2025-01-15T10:35:00Z"
source_script: "script.yaml"

audio:
  - scene_id: 1
    dialogue_file: "scene_001_dialogue.wav"
    sfx_file: "scene_001_sfx.wav"
    mixed_file: "scene_001.wav"
    duration_sec: 4.5
    audio_prompt: "rain falling on pavement, distant thunder"
    dialogue:
      - character: "detective"
        text: "This city never sleeps..."
        start_sec: 0.0
        end_sec: 2.1
        
  - scene_id: 2
    dialogue_file: "scene_002_dialogue.wav"
    sfx_file: "scene_002_sfx.wav"
    mixed_file: "scene_002.wav"
    duration_sec: 3.2
    audio_prompt: "tense ambient, rain dripping"
```

**clips.yaml:**

```yaml
project: "my_episode"
stage: "clips"
created_at: "2025-01-15T10:40:00Z"
source_scenes: "scenes/scenes.yaml"
source_audio: "audio/audio.yaml"

clips:
  - scene_id: 1
    file: "scene_001.mp4"
    duration_sec: 5.0
    motion_prompt: "slow zoom in, coat slightly moving in wind"
    runway_job_id: "job_abc123"
```

## 6. Reference System

### 6.1 Reference Types

| Type | Content | Usage |
|------|---------|-------|
| Character | Visual description, reference image, voice ID | Injected into scene prompts, TTS |
| Location | Setting description, reference image | Background consistency |
| Style | Art direction, color palette, visual rules | Applied to all generations |

### 6.2 Reference Library

Persistent storage organized by **groups** (universe/series):

- Each group contains all its assets together (characters, locations, style)
- Scripts specify which group to use
- Groups are self-contained and portable
- Enables multiple series with distinct universes

### 6.3 Reference Workflow

**Create new reference:**

```
User prompt → LLM generates description → Recraft generates image → Save to library
```

**Reuse existing:**

```
Script generation receives available references → LLM writes script using known characters
```

## 7. Key Components

### 7.1 Reference Manager

- CRUD operations for characters, locations, styles
- Reference image generation via Recraft V3
- Library persistence (JSON + images)

### 7.2 Narrative Engine

- Receives available references as context
- Generates YAML script using known characters/locations
- Can request new references if needed
- Pydantic validation with self-correction loop

### 7.3 Scene Generator

- Expands `{character_id}` and `{location_id}` placeholders with visual prompts
- Appends group style to all prompts
- Recraft V3 API integration

### 7.4 Audio Engine

- TTS: Maps characters to ElevenLabs voice IDs
- SFX: Generates ambient audio from `audio_prompt` (ElevenLabs Sound Effects)
- Word-level timestamps for bubble sync
- Mixes dialogue + SFX per scene

### 7.5 Animator

- Image-to-video via Runway Gen-3 API
- Uses motion_prompt from script for camera/character movement
- Async job handling (polling for completion)
- Per-scene clip generation

### 7.6 Exporter

- Overlays speech bubbles on video clips (Pillow/CairoSVG)
- Syncs audio with video using timestamps
- Combines clips into timeline
- Adds transitions between scenes
- Final encoding (FFmpeg)

## 8. Data Structures

### 8.1 Group Structure

```yaml
# library/noir_detective/group.yaml
id: "noir_detective"
name: "Noir Detective Series"
style:
  art_direction: "dark noir comic, high contrast, dramatic shadows"
  color_palette: "muted blues, deep blacks, yellow accents"

characters:
  - id: "detective"
    name: "Max"
    description: "Young man, 25yo, short black hair, trench coat"
    visual_prompt: "young man, short black hair, worn trench coat, noir style"
    voice_id: "elevenlabs_voice_xyz"
    image: "detective.png"

  - id: "femme_fatale"
    name: "Clara"
    description: "Mysterious woman, red lipstick, elegant dress"
    visual_prompt: "mysterious woman, red lips, black elegant dress, noir style"
    voice_id: "elevenlabs_voice_abc"
    image: "femme_fatale.png"

locations:
  - id: "city_night"
    name: "Night City"
    description: "Rain-soaked streets, neon signs, fog"
    visual_prompt: "noir city street, rain, neon reflections, fog, night"
    image: "city_night.png"
```

### 8.2 Script (uses group)

```yaml
title: "Episode 1"
group: "noir_detective"
scenes:
  - id: 1
    location: "city_night"
    visual_prompt: "{detective} standing on rooftop, {city_night}, dramatic angle"
    motion_prompt: "slow zoom in, coat slightly moving in wind, city lights flickering"
    audio_prompt: "rain falling on pavement, distant thunder, city traffic below"
    dialogue:
      - character: "detective"
        text: "This city never sleeps..."

  - id: 2
    location: "city_night"
    visual_prompt: "{detective} and {femme_fatale} facing each other, tense mood"
    motion_prompt: "subtle camera pan left to right, characters breathing slightly"
    audio_prompt: "tense ambient music, rain dripping, distant police siren"
    dialogue:
      - character: "femme_fatale"
        text: "You're in over your head, detective."
```

**Prompt types:**

- `visual_prompt` — Scene image generation (Recraft)
- `motion_prompt` — Camera/character animation (Runway)
- `audio_prompt` — Ambient sounds/SFX (ElevenLabs Sound Effects)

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
│   │   ├── group.yaml
│   │   └── *.png
│   └── /space_adventure
│       ├── group.yaml
│       └── *.png
├── /output                     # Generated projects
│   └── /my_episode
│       ├── prompt.txt          # Copy of user prompt
│       ├── script.yaml         # Stage 2: script
│       ├── /scenes             # Stage 3: images
│       │   ├── scenes.yaml
│       │   └── *.png
│       ├── /audio              # Stage 4: audio
│       │   ├── audio.yaml
│       │   └── *.wav
│       ├── /clips              # Stage 5: animated clips
│       │   ├── clips.yaml
│       │   └── *.mp4
│       └── final.mp4           # Stage 6: export
├── /src
│   ├── cli/                    # CLI commands
│   ├── agents/                 # PydanticAI agent definitions
│   ├── group/                  # Group manager
│   ├── script/                 # Narrative engine
│   ├── scenes/                 # Scene generator
│   ├── audio/                  # Audio engine
│   ├── animate/                # Animator
│   └── export/                 # Final export
└── config.yaml
```

## 10. Configuration

```yaml
providers:
  llm:
    provider: anthropic
    model: claude-sonnet-4-20250514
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
| Cloud-only for prototype | Faster dev; no GPU setup; focus on pipeline |
| Recraft V3 for images | Style references; character consistency; simple API |
| ElevenLabs for TTS | High quality voices; timestamp support |
| Runway for animation | Cloud image-to-video; subtle motion; no local GPU |

## 13. Next Steps

1. Set up project structure and CLI framework
2. Implement group manager (`cartoon group`)
3. Implement script generator (`cartoon script`)
4. Implement scene generator (`cartoon scenes`)
5. Implement audio engine (`cartoon audio`)
6. Implement animator (`cartoon animate`)
7. Implement exporter (`cartoon export`)
8. Add `cartoon run` for full pipeline
9. Integration testing
