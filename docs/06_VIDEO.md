# Video Generation (Image-to-Video Animation)

## Overview

Stage 5 of the pipeline: Convert static scene images into animated video clips using Runway Gen-3 API. Each scene image becomes a short video clip with subtle camera movement and character animation.

## Pipeline Position

```
Audio (timing known) → Scenes (images) → **Video** → Export
```

Video generation happens after audio so clip duration matches the audio length for each scene.

## Provider

| Provider | Model | Purpose |
|----------|-------|---------|
| Runway | Gen-3 Alpha Turbo | Image-to-video with motion prompts (cheapest) |

**SDK**: Official `runwayml` Python package ([docs](https://docs.dev.runwayml.com/))

**Note**: Gen-4 models available for higher quality but cost more credits.

## Input/Output

**Input:**

- Scene images from `output/{project}/scenes/`
- Audio files from `output/{project}/audio/` (for duration)
- Script with `motion_prompt` per scene

**Output:**

- Video clips in `output/{project}/clips/`
- File pattern: `scene_{id:03d}.mp4`
- No manifest needed (duration read from MP4, motion prompt in script.yaml)

## Motion Prompts

Each scene in the script has a `motion_prompt` describing desired animation:

```yaml
scenes:
  - id: 1
    motion_prompt: "slow pan across cityscape, rain falling"
  - id: 2
    motion_prompt: "slow zoom in, coat moving in wind"
  - id: 3
    motion_prompt: "subtle camera pan left to right, characters breathing"
```

**Motion prompt guidelines:**

- Keep movements subtle (motion comic, not action movie)
- Focus on: camera movement, ambient motion, character breathing
- Avoid: rapid action, complex transformations
- Duration: 5-10 seconds per clip (Runway limit)

## Runway SDK

### Installation

```bash
uv add runwayml
```

### Generation Request

```python
@dataclass
class VideoGenerationRequest:
    image_uri: str           # Source image URL or base64
    prompt: str              # Motion prompt
    duration: int = 5        # Seconds (5 or 10)
    ratio: str = "768:1280"  # Vertical for shorts (Runway format)
```

### Task-Based Flow

The official SDK handles polling automatically:

```python
from runwayml import RunwayML, TaskFailedError

client = RunwayML()  # Uses RUNWAYML_API_SECRET env var

try:
    # Submit and wait for completion (SDK handles polling)
    task = client.image_to_video.create(
        model='gen3a_turbo',
        ratio='768:1280',  # Runway requires this format, not 9:16
        prompt_image='data:image/png;base64,...',  # or URL
        prompt_text='slow camera pan, subtle movement',
        duration=5,
    ).wait_for_task_output()

    video_url = task.output[0]
except TaskFailedError as e:
    print('Generation failed:', e.task_details)
```

### Duration Matching

Clip duration should match audio duration:

- Read WAV file duration
- Round to Runway's supported durations (5s or 10s)
- If audio > 10s, generate 10s clip (will be trimmed in export)

```python
def get_runway_duration(audio_duration: float) -> int:
    if audio_duration <= 5:
        return 5
    return 10
```

## CLI Commands

```bash
# Generate all clips for episode
uv run cartoon animate generate --project shadows_of_angels --episode 1

# Generate single scene clip
uv run cartoon animate generate --project shadows_of_angels --episode 1 --scene 3

# Standalone project
uv run cartoon animate generate --project noir_oneshot
```

## Service Interface

```python
def generate_scene_clip(
    scene: ScriptScene,
    group: Group,
    project: Project,
    clips_dir: Path,
    audio_duration: float,
) -> Path:
    """Generate video clip for a single scene."""

def generate_episode_clips(
    project_id: str,
    episode_num: int,
    scene_id: int | None = None,
) -> None:
    """Generate clips for all scenes in an episode."""

def generate_standalone_clips(
    project_id: str,
    scene_id: int | None = None,
) -> None:
    """Generate clips for a standalone project."""
```

## Error Handling

- **Job timeout**: Runway jobs can take 1-3 minutes. Set reasonable timeout (5 min).
- **Generation failure**: Log error, skip scene, continue with others.
- **Rate limiting**: Implement exponential backoff between requests.

```python
MAX_POLL_ATTEMPTS = 60  # 5 minutes with 5s interval
POLL_INTERVAL = 5  # seconds
```

## Module Structure

```
cartoon_genai/animate/
├── __init__.py
├── constants.py      # CLIPS_DIR, CLIP_FILE_PATTERN, timeouts
├── service.py        # generate_scene_clip, generate_episode_clips

cartoon_genai/commons/
└── runway.py         # RunwayClient, VideoGenerationRequest
```

## Constants

```python
# animate/constants.py
CLIPS_DIR = "clips"
CLIP_FILE_PATTERN = "scene_{:03d}.mp4"

MAX_POLL_ATTEMPTS = 60
POLL_INTERVAL_SEC = 5

# Runway durations
DURATION_SHORT = 5
DURATION_LONG = 10
```

## Runway Client

Uses official `runwayml` SDK (no custom client needed):

```python
# commons/runway.py
from runwayml import RunwayML

_client: RunwayML | None = None

def get_runway_client() -> RunwayML:
    global _client
    if _client is None:
        _client = RunwayML()  # Uses RUNWAYML_API_SECRET env var
    return _client
```

## Configuration

Environment variable (in `.env`):

```bash
RUNWAYML_API_SECRET=your_runway_api_key
```

Optional settings in `cartoon_genai/settings.py`:

```python
runway_model: str = Field(default="gen3a_turbo")  # cheapest option
```

## Workflow Example

```python
# 1. Load scene and audio duration
scene = script.scenes[0]
audio_path = audio_dir / f"scene_{scene.id:03d}.wav"
duration = get_wav_duration(audio_path)

# 2. Create motion prompt with context
motion_prompt = f"{scene.motion_prompt}, {group.style.art_direction}"

# 3. Submit to Runway
client = get_runway_client()
request = VideoGenerationRequest(
    image_path=str(scenes_dir / f"scene_{scene.id:03d}.png"),
    prompt=motion_prompt,
    duration=get_runway_duration(duration),
)
job = client.submit_image_to_video(request)

# 4. Poll until complete
while job.status in ("pending", "processing"):
    time.sleep(POLL_INTERVAL_SEC)
    job = client.get_job_status(job.id)

# 5. Download and save
video_bytes = client.download_video(job.output_url)
clip_path = clips_dir / f"scene_{scene.id:03d}.mp4"
clip_path.write_bytes(video_bytes)
```

## Integration Notes

- Runway clips may not match exact audio duration
- Export stage handles sync (trim/loop video to match audio)
- Motion prompts should complement, not override, the source image
- Keep prompts focused on camera and subtle motion
