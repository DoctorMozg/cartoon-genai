# Music Generation with MusicGen

## Overview

Background music generation using Facebook's MusicGen-large model running locally on GPU. Generates continuous 60-120 second music tracks to cover the entire video duration.

## Why MusicGen?

| Aspect | ElevenLabs SFX | MusicGen-large |
|--------|----------------|----------------|
| Max Duration | 22 seconds | Unlimited (via continuation) |
| Quality | Sound effects focused | Purpose-built for music |
| Cost | Per-generation API cost | Free (local GPU) |
| Control | Text prompt only | Text + melody conditioning |
| VRAM | N/A | ~20GB for large model |

**Key advantage**: MusicGen generates coherent, long-form music while ElevenLabs is limited to short sound effects.

## Model Selection

| Model | Parameters | VRAM | Quality | Use Case |
|-------|------------|------|---------|----------|
| `musicgen-small` | 300M | ~4GB | Good | Testing, low VRAM |
| `musicgen-medium` | 1.5B | ~10GB | Better | Balanced option |
| `musicgen-large` | 3.3B | ~20GB | Best | Production (24GB GPU) |

For 24GB VRAM: Use `musicgen-large` for highest quality output.

## Pipeline Position

```
Script → Audio → Scenes → Animate → Export
           ↓
    ┌──────────────────────────┐
    │  Per-scene audio:        │
    │  • Dialogue (ElevenLabs) │
    │  • SFX (ElevenLabs)      │
    │                          │
    │  Episode-wide:           │
    │  • Music (MusicGen) ←NEW │
    └──────────────────────────┘
```

Music is generated once per episode, then mixed into scene audio at export time.

## Generation Strategy

### Duration Handling

MusicGen generates up to 22 seconds per inference. For 60-120 second videos:

**Loop-based approach:**
1. Generate 22-second chunk with "loopable" prompt suffix
2. Loop audio to cover full duration
3. Apply crossfade at loop points (3 seconds)

### Prompt Design

Music prompts should specify:
- **Genre/mood**: dark ambient, tense orchestral, melancholic piano
- **Tempo**: slow, medium, fast
- **Instruments**: strings, synth, percussion
- **Loop hint**: "seamless loop, continuous"

```yaml
# group.yaml
music_prompt: "dark ambient electronic, slow tempo, atmospheric synth pads, 
               subtle tension, cinematic underscore, seamless loop"
```

## Music Prompt Guidelines

### Align with Story Beats

Episode structure follows five beats. Music should support the overall arc:

| Beat | Mood | Music Keywords |
|------|------|----------------|
| Hook | Tension, urgency | tense, building, dramatic, urgent |
| Conflict | Stakes, pressure | intense, driving, ominous |
| Complication | Change, uncertainty | shifting, unsettling, darker |
| Decision | Weight, consequence | heavy, deliberate, somber |
| Ending | Resolution or dread | resolving OR haunting, fading |

### Emotion Keywords (from script emotions)

Use these emotion descriptors that match script dialogue tags:

| Emotion | Music Descriptors |
|---------|-------------------|
| tense | suspenseful, building tension, uneasy |
| haunted | ghostly, spectral, eerie, lingering dread |
| mysterious | enigmatic, shadowy, uncertain |
| solemn | grave, serious, mournful |
| fearful | anxious, nervous, creeping |
| desperate | frantic undertone, urgent, strained |
| sinister | menacing, dark, threatening |
| wistful | nostalgic, longing, bittersweet |
| cold | distant, hollow, empty |

### Genre-Specific Templates

**Post-apocalyptic / Zombie:**
```
desolate ambient, sparse piano, distant drones, 
wind textures, haunting, slow tempo, hopeless, 
seamless loop, no percussion
```

**Noir / Detective:**
```
dark jazz undertones, smoky atmosphere, 
solo saxophone hints, urban night, mysterious,
slow blues tempo, film noir, seamless loop
```

**Horror / Supernatural:**
```
creeping ambient, dissonant strings, 
low frequency drones, unsettling, 
building dread, sparse notes, seamless loop
```

**Action / Thriller:**
```
tense electronic, pulsing synth bass, 
rhythmic urgency, cinematic tension,
driving tempo, no drop, seamless loop
```

### Prompt Structure

Follow this order for consistent results:

```
[genre] + [tempo] + [instruments] + [mood] + [texture] + [loop hint]
```

**Example:**
```
dark ambient electronic, slow tempo, 
atmospheric synth pads and distant strings,
haunting and desolate, sparse textures,
seamless loop, no vocals, no drums
```

### Rules

1. **Always end with**: "seamless loop" or "loopable, continuous"
2. **Always include**: "no vocals" (MusicGen struggles with clean loops if vocals present)
3. **Avoid**: specific artist/song references, complex rhythm changes
4. **Keep it**: under 40 words (longer prompts reduce coherence)
5. **Match group mood**: music_prompt in group.yaml should match group's overall tone

## Module Structure

```
cartoon_genai/music/
├── __init__.py
├── constants.py      # MODEL_ID, SAMPLE_RATE, MAX_DURATION, etc.
├── service.py        # generate_music, load_model
└── generator.py      # MusicGenerator class (model wrapper)
```

## Constants

```python
# music/constants.py
MODEL_ID = "facebook/musicgen-large"
SAMPLE_RATE = 32000
MAX_GENERATION_SECONDS = 22
CROSSFADE_SECONDS = 3.0
MUSIC_FILENAME = "background_music.wav"
DEFAULT_DURATION_SECONDS = 90
```

## Service Interface

```python
# music/service.py

def generate_episode_music(
    prompt: str,
    duration_seconds: float,
    output_path: Path,
    use_loop: bool = True,
) -> Path:
    """Generate background music for episode."""

def load_musicgen_model() -> MusicGen:
    """Load MusicGen model (lazy singleton)."""
```

## Generator Class

```python
# music/generator.py

class MusicGenerator:
    def __init__(self, model_id: str = MODEL_ID):
        self.model = None
        self.model_id = model_id
    
    def load(self) -> None:
        """Load model to GPU (lazy initialization)."""
    
    def generate(
        self,
        prompt: str,
        duration_seconds: float,
    ) -> AudioSegment:
        """Generate music from text prompt."""
    
    def generate_looped(
        self,
        prompt: str,
        target_duration: float,
        chunk_duration: float = 22.0,
    ) -> AudioSegment:
        """Generate loopable music for target duration."""
    
    def unload(self) -> None:
        """Unload model from GPU to free VRAM."""
```

## Implementation Details

### Model Loading

```python
from transformers import MusicgenForConditionalGeneration, MusicgenProcessor

def load_model(model_id: str) -> tuple:
    processor = MusicgenProcessor.from_pretrained(model_id)
    model = MusicgenForConditionalGeneration.from_pretrained(model_id)
    if torch.cuda.is_available():
        model = model.to("cuda")
    return model, processor
```

### Generation Flow

```python
import torch
from pydub import AudioSegment

def generate_chunk(model, processor, prompt: str) -> AudioSegment:
    inputs = processor(text=[prompt], padding=True, return_tensors="pt")
    if torch.cuda.is_available():
        inputs = inputs.to("cuda")
    
    max_tokens = int(22 * 50)  # 22 seconds * 50 tokens/second
    
    with torch.inference_mode():
        audio_values = model.generate(**inputs, max_new_tokens=max_tokens)
    
    audio_array = audio_values[0, 0].cpu().numpy()
    return AudioSegment(audio_array.tobytes(), frame_rate=32000, sample_width=4, channels=1)
```

### Loop Extension

```python
def extend_with_loop(
    audio: AudioSegment,
    target_duration_ms: int,
    crossfade_ms: int = 3000,
) -> AudioSegment:
    if len(audio) >= target_duration_ms:
        return audio[:target_duration_ms]
    
    # Calculate loops needed
    effective_chunk = len(audio) - crossfade_ms
    loops_needed = (target_duration_ms - len(audio)) // effective_chunk + 1
    
    result = audio
    for _ in range(loops_needed):
        result = result.append(audio, crossfade=crossfade_ms)
        if len(result) >= target_duration_ms:
            break
    
    return result[:target_duration_ms]
```

## Integration with Audio Pipeline

### Current Flow (audio/service.py)

```python
def generate_episode_audio(project_id, episode_num):
    # 1. Generate dialogue + SFX for each scene
    for scene in scenes:
        generate_scene_audio(scene, ...)
    
    # 2. Generate music (ElevenLabs SFX - limited)
    if group.music_prompt:
        music_path = generate_episode_music(group, total_duration, audio_dir)
        _apply_music_to_scenes(...)
```

### New Flow

```python
def generate_episode_audio(project_id, episode_num):
    # 1. Generate dialogue + SFX for each scene
    for scene in scenes:
        generate_scene_audio(scene, ...)
    
    # 2. Generate music (MusicGen - unlimited duration)
    if group.music_prompt:
        from cartoon_genai.music import generate_music_track
        music_path = generate_music_track(
            prompt=group.music_prompt,
            duration_seconds=total_duration,
            output_path=audio_dir / MUSIC_FILENAME,
        )
        _apply_music_to_scenes(...)
```

## CLI Commands

```bash
# Generate music for episode
uv run cartoon music generate --project my_project --episode 1

# Generate music standalone
uv run cartoon music generate --project my_project

# Preview music (generate 22s sample)
uv run cartoon music preview --prompt "dark ambient synth, slow, tension"

# Regenerate music only (skip dialogue/sfx)
uv run cartoon audio generate --project my_project --episode 1 --music-only
```

## Configuration

### project.yaml

```yaml
audio:
  sample_rate: 44100
  channels: 2
  format: "wav"

music:
  enabled: true
  model: "facebook/musicgen-large"  # or medium/small
  duration_strategy: "loop"         # or "continuation"
  volume_db: -12                    # Background music volume
```

### group.yaml

```yaml
music_prompt: |
  dark ambient electronic, slow tempo, 
  atmospheric synth pads and distant strings,
  haunting and desolate, sparse textures,
  seamless loop, no vocals, no drums
```

## Memory Management

MusicGen-large uses ~20GB VRAM. Memory strategy:

1. **Lazy loading**: Load model only when music generation is requested
2. **Explicit unload**: Free GPU memory after generation
3. **No concurrent diffusion**: Don't run MusicGen while image generation is active

```python
# Context manager for safe GPU usage
@contextmanager
def musicgen_context():
    generator = MusicGenerator()
    try:
        generator.load()
        yield generator
    finally:
        generator.unload()
        torch.cuda.empty_cache()
```

## Dependencies

Uses `transformers` library (already in project dependencies):

```toml
[project.dependencies]
transformers = ">=4.40.0"  # Includes MusicGen support
torch = ">=2.0"            # PyTorch with CUDA
```

**Note**: No additional dependencies needed. MusicGen is included in Hugging Face Transformers.

## Output Structure

```
output/my_episode/
├── audio/
│   ├── scene_001.wav
│   ├── scene_001_dialogue.wav
│   ├── scene_001_sfx.wav
│   ├── ...
│   └── background_music.wav   # MusicGen output
└── ...
```

## Error Handling

| Error | Handling |
|-------|----------|
| VRAM insufficient | Fall back to musicgen-medium or musicgen-small |
| Model load failure | Retry once, then fail with clear error |
| Generation timeout | Set max 120s timeout, retry once |
| Empty prompt | Use genre-based default prompt |

## Common Mistakes

| ❌ Avoid | ✅ Instead |
|---------|-----------|
| "like Hans Zimmer" | "cinematic orchestral, epic" |
| "upbeat then slow" | Pick one tempo for looping |
| "with singing" | "no vocals" |
| Long prompts (50+ words) | Keep under 40 words |
| "drums and percussion" | "no drums" (cleaner loops) |

## Testing Checklist

- [ ] Model loads correctly on 24GB GPU
- [ ] 22-second generation completes in reasonable time (~20-40s)
- [ ] Loop extension produces seamless audio
- [ ] Memory is freed after generation
- [ ] Integration with existing audio pipeline works
- [ ] Music volume mixing is balanced with dialogue

## Performance Expectations

| Metric | Expected Value |
|--------|----------------|
| Model load time | 10-20 seconds |
| 22s generation time | 20-40 seconds |
| VRAM usage (large) | 18-22 GB |
| Output sample rate | 32 kHz |

## Future Improvements

1. **Melody conditioning**: Use generated melody as input for style consistency
2. **Scene-specific music**: Generate different music for different scene moods
3. **Music transitions**: Fade between different music sections at scene breaks
4. **Caching**: Cache generated music for reuse across episodes with same prompt

