# Audio Generation

## Overview

Audio is generated **before** scene images to determine exact timing for animation. Each scene produces three audio tracks that are mixed into a final per-scene audio file.

## Audio Components

| Component | Source | API | Purpose |
|-----------|--------|-----|---------|
| Dialogue | `scene.text` + `character.voice_id` | ElevenLabs TTS | Character speech |
| SFX | `scene.audio_prompt` | ElevenLabs Sound Effects | Ambient sounds |
| Mixed | Dialogue + SFX | Local (pydub) | Final audio for scene |

## Pipeline Position

```
Script → [Audio] → Scenes → Animate → Export
                ↓
         Provides duration for animation timing
```

Audio must be generated first because:

- Runway clips need exact duration to match speech
- Scene transitions sync to audio beats
- SFX length affects pacing

## Voice Mapping

Voices are mapped from `group.yaml`:

```yaml
characters:
  - id: "jack_malone"
    name: "Jack"
    voice_id: "pNInz6obpgDQGcFmaJgB"  # ElevenLabs voice ID

  - id: "vivian_cross"
    voice_id: "21m00Tcm4TlvDq8ikWAM"

narrator:
  voice_id: "EXAVITQu4vr4xnSDxMaL"
```

The audio engine looks up `voice_id` by matching `scene.character` to:

1. Character ID in `group.characters`
2. `"narrator"` → `group.narrator.voice_id`

## Audio Prompts

Each scene has an `audio_prompt` for ambient sounds:

```yaml
scenes:
  - id: 1
    character: "narrator"
    text: "The city had a way of swallowing people whole."
    audio_prompt: "rain falling on pavement, distant thunder, city traffic below"
```

Good audio prompts include:

- **Environment sounds**: rain, wind, traffic, crowd murmur
- **Specific effects**: footsteps, door creaking, glass breaking
- **Mood layers**: tense ambient drone, soft jazz, ominous low hum
- **Spatial cues**: distant sirens, echoing footsteps, muffled voices

## ElevenLabs SDK

Using the official [ElevenLabs Python SDK](https://elevenlabs.io/docs/developers/quickstart):

### Text-to-Speech

```python
from elevenlabs.client import ElevenLabs

client = ElevenLabs(api_key="...")
audio = client.text_to_speech.convert(
    text="The city had a way of swallowing people whole.",
    voice_id="JBFqnCBsd6RMkjVDRZzb",
    model_id="eleven_multilingual_v2",
    output_format="mp3_44100_128",  # MP3 at 44.1kHz, 128kbps
)
```

### Sound Effects

```python
audio = client.text_to_sound_effects.convert(
    text="rain falling on pavement, distant thunder, city traffic below",
    duration_seconds=5.0,  # Match dialogue duration
)
```

SFX duration should match or slightly exceed dialogue duration.

## Output Structure

```
output/my_episode/
├── audio/
│   ├── scene_001.wav           # Mixed (dialogue + sfx)
│   ├── scene_001_dialogue.wav  # TTS only
│   ├── scene_001_sfx.wav       # SFX only
│   ├── scene_002.wav
│   ├── scene_002_dialogue.wav
│   ├── scene_002_sfx.wav
│   └── ...
└── ...
```

No manifest needed:

- **File names**: Derived from scene ID (`scene_{id:03d}.wav`)
- **Duration**: Read from WAV file header
- **Character**: Already in `script.yaml`
- **Completion check**: File existence

## Audio Settings (project.yaml)

Audio settings are defined in `project.yaml`:

```yaml
# project.yaml
name: "shadows_of_angels"
group: "shadows_of_angels"
mode: "serial"
created_at: "2025-01-15T10:25:00Z"

output:
  resolution: "1080x1920"
  fps: 30
  format: "mp4"

audio:
  sample_rate: 44100
  channels: 2
  format: "wav"
```

## Reading Duration

Duration is read directly from WAV files using `pydub`:

```python
from pydub import AudioSegment

def get_duration_ms(audio_path: Path) -> int:
    audio = AudioSegment.from_wav(audio_path)
    return len(audio)
```

Used by:

- **Animator**: Runway clip duration
- **Exporter**: Timeline assembly

## Mixing Strategy

1. **Generate dialogue** via TTS → get actual duration
2. **Generate SFX** with duration matching dialogue (+ 0.5s buffer)
3. **Mix layers**:
   - Dialogue at 100% volume (foreground)
   - SFX at 30-50% volume (background)
   - SFX fades in/out at scene boundaries
4. **Normalize** mixed output to -3dB peak

```python
# Mixing with pydub
dialogue = AudioSegment.from_wav("scene_001_dialogue.wav")
sfx = AudioSegment.from_wav("scene_001_sfx.wav")

# Adjust SFX volume and length
sfx = sfx - 6  # Reduce by 6dB
sfx = sfx[:len(dialogue) + 500]  # Trim to dialogue + buffer
sfx = sfx.fade_in(200).fade_out(300)

# Mix
mixed = dialogue.overlay(sfx, position=0)
mixed = mixed.normalize()
mixed.export("scene_001.wav", format="wav")
```

## CLI Commands

```bash
# Generate audio for all scenes
uv run cartoon audio generate --project shadows_of_angels --episode 1

# Regenerate single scene
uv run cartoon audio generate --project shadows_of_angels --episode 1 --scene 3

# Standalone project
uv run cartoon audio generate --project the_midnight_caller
```

## Schemas

### AudioSettings (in project.py)

```python
class AudioSettings(BaseModel):
    sample_rate: int = 44100
    channels: int = 2
    format: str = "wav"
```

No additional schemas needed — file naming is convention-based.

## Module Structure

```
cartoon_genai/commons/
├── elevenlabs.py       # ElevenLabs TTS and SFX client

cartoon_genai/audio/
├── __init__.py
├── constants.py        # DIALOGUE_VOLUME, SFX_VOLUME, FADE_MS, file patterns
└── service.py          # generate_audio, generate_scene_audio, mix_audio
```

## ElevenLabs Client

```python
# cartoon_genai/commons/elevenlabs.py

class ElevenLabsClient:
    def generate_speech(
        self,
        text: str,
        voice_id: str,
        output_format: str = "mp3_44100_128",
    ) -> bytes:
        """Generate TTS audio, returns MP3 bytes."""

    def generate_sfx(
        self,
        prompt: str,
        duration_seconds: float | None = None,
    ) -> bytes:
        """Generate sound effects, returns MP3 bytes."""


def get_elevenlabs_client() -> ElevenLabsClient:
    """Get configured ElevenLabs client."""
```

MP3 output is converted to WAV using pydub for mixing and export.

## Service Functions

```python
# cartoon_genai/audio/service.py

async def generate_project_audio(
    project_id: str,
    episode_num: int | None = None,
) -> None:
    """Generate audio for all scenes in a project/episode."""

async def generate_scene_audio(
    project_id: str,
    scene: ScriptScene,
    group: Group,
    audio_dir: Path,
) -> None:
    """Generate audio files for a single scene."""

def mix_audio(
    dialogue_path: Path,
    sfx_path: Path,
    output_path: Path,
) -> None:
    """Mix dialogue and SFX into output file."""

def get_duration_ms(audio_path: Path) -> int:
    """Read duration from WAV file."""

def get_audio_path(project_id: str, episode_num: int | None = None) -> Path:
    """Get audio directory for project/episode."""
```

## Error Handling

| Error | Handling |
|-------|----------|
| Voice ID not found | Fail with clear error message |
| TTS API failure | Retry 3x, then fail |
| SFX API failure | Retry 3x, then fail |
| Empty text | Skip dialogue, use SFX only |
| Empty audio_prompt | Skip SFX, use dialogue only |

## Voice Management

### Getting Voice IDs

Three options for obtaining voice IDs:

**1. Pre-made voices** — Use ElevenLabs library:

```bash
uv run cartoon voice list
```

**2. Voice design** — Generate from text description:

```bash
uv run cartoon voice design \
  --name "Jack Malone" \
  --description "Middle-aged male, gravelly, world-weary detective"
```

**3. Voice cloning** — Clone from audio sample (via ElevenLabs dashboard)

### Voice Consistency

For consistent character voices across episodes:

- Store `voice_id` in `group.yaml` (not per-episode)
- Generate voices during group creation
- Use same ElevenLabs model for all scenes

## Dependencies

```toml
[project.dependencies]
elevenlabs = "^2.27"   # Official ElevenLabs SDK
pydub = "^0.25"        # Audio mixing
```

System requirements:

- `ffmpeg` installed (required by pydub)
