# Export (Final Video Compositing)

## Overview

Stage 6 of the pipeline: Combine video clips with audio and apply transitions to produce the final video file.

## Pipeline Position

```
Audio → Scenes → Animate → **Export** → final.mp4
```

Export is the final stage that assembles all generated assets into a publishable video.

## Input/Output

**Input:**
- Video clips from `clips/` (MP4)
- Mixed audio from `audio/` (WAV)
- Script with transition types per scene

**Output:**
- `final.mp4` in project directory
- Ready for upload to TikTok, Reels, Shorts

## Key Operations

### 1. Audio-Video Sync

Runway clips may not match exact audio duration. Export handles this:

```python
def sync_clip_to_audio(clip_path: Path, audio_path: Path) -> VideoClip:
    clip = VideoFileClip(str(clip_path))
    audio = AudioFileClip(str(audio_path))
    
    if clip.duration > audio.duration:
        # Trim video to match audio
        clip = clip.subclip(0, audio.duration)
    elif clip.duration < audio.duration:
        # Loop/freeze last frame to extend
        clip = clip.loop(duration=audio.duration)
    
    return clip.set_audio(audio)
```

### 2. Transitions

Apply transitions between scenes based on script:

| Type | Effect | Duration |
|------|--------|----------|
| `cut` | Instant switch | 0s |
| `fade` | Fade to black, then in | 0.5s |
| `dissolve` | Cross-dissolve | 0.5s |

```python
def apply_transition(clip1: VideoClip, clip2: VideoClip, transition: str) -> VideoClip:
    if transition == "cut":
        return concatenate_videoclips([clip1, clip2])
    elif transition == "fade":
        return concatenate_videoclips([
            clip1.fadeout(0.25),
            clip2.fadein(0.25)
        ])
    elif transition == "dissolve":
        return CompositeVideoClip([
            clip1,
            clip2.set_start(clip1.duration - 0.5).crossfadein(0.5)
        ])
```

### 3. Final Encoding

Encode to MP4 with settings optimized for social platforms:

```python
final.write_videofile(
    "final.mp4",
    codec="libx264",
    audio_codec="aac",
    fps=30,
    preset="medium",
    bitrate="8M",
)
```

## CLI Commands

```bash
# Export episode to final video
uv run cartoon export --project shadows_of_angels --episode 1

# Standalone project
uv run cartoon export --project the_midnight_caller

# Custom output settings
uv run cartoon export --project shadows_of_angels --episode 1 --fps 24 --bitrate 10M
```

## Service Interface

```python
def export_episode(
    project_id: str,
    episode_num: int,
) -> Path:
    """Export episode to final.mp4"""

def export_standalone(
    project_id: str,
) -> Path:
    """Export standalone project to final.mp4"""
```

## Module Structure

```
cartoon_genai/export/
├── __init__.py
├── constants.py      # FINAL_FILENAME, transition durations, encoding settings
├── service.py        # export_episode, export_standalone
└── transitions.py    # apply_cut, apply_fade, apply_dissolve
```

## Constants

```python
# export/constants.py
FINAL_FILENAME = "final.mp4"

TRANSITION_DURATION = 0.5  # seconds
FADE_DURATION = 0.25

# Encoding defaults
DEFAULT_FPS = 30
DEFAULT_CODEC = "libx264"
DEFAULT_AUDIO_CODEC = "aac"
DEFAULT_BITRATE = "8M"
DEFAULT_PRESET = "medium"
```

## Dependencies

Uses `moviepy` for video compositing:

```python
from moviepy.editor import (
    VideoFileClip,
    AudioFileClip,
    CompositeVideoClip,
    concatenate_videoclips,
)
```

## Configuration

Settings from `project.yaml`:

```yaml
output:
  resolution: "1080x1920"
  fps: 30
  format: "mp4"
```

## Workflow Example

```python
def export_episode(project_id: str, episode_num: int) -> Path:
    script = load_script(project_id, episode_num)
    base_path = get_episode_path(project_id, episode_num, script.title)
    
    clips = []
    for scene in script.scenes:
        clip_path = base_path / "clips" / f"scene_{scene.id:03d}.mp4"
        audio_path = base_path / "audio" / f"scene_{scene.id:03d}.wav"
        
        # Sync clip to audio
        synced = sync_clip_to_audio(clip_path, audio_path)
        clips.append((synced, scene.transition))
    
    # Apply transitions
    final = assemble_with_transitions(clips)
    
    # Export
    output_path = base_path / FINAL_FILENAME
    final.write_videofile(str(output_path), **encoding_settings)
    
    return output_path
```

## Error Handling

- **Missing clips**: Fail with clear error listing missing scene IDs
- **Missing audio**: Fail with clear error listing missing scene IDs
- **Encoding failure**: Log FFmpeg output, suggest checking disk space

## Platform Optimization

Output is optimized for vertical short-form video:

| Platform | Max Duration | Resolution | Format |
|----------|--------------|------------|--------|
| TikTok | 10 min | 1080x1920 | MP4 |
| Reels | 90 sec | 1080x1920 | MP4 |
| Shorts | 60 sec | 1080x1920 | MP4 |

The pipeline targets 50-90 second episodes to fit all platforms.

