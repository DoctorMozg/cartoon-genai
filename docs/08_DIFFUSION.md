# Video Generation

## Overview

This module handles video clip generation from static images using **Stable Video Diffusion (SVD-XT)** with **RIFE neural frame interpolation**.

## Current: SVD-XT + RIFE + EDSR

| Setting | Value |
|---------|-------|
| Model | `stabilityai/stable-video-diffusion-img2vid-xt` |
| Native resolution | 576×1024 (9:16 vertical) |
| Final resolution | 1080×1920 (Full HD vertical) |
| Raw output | 25 frames at 6fps (~4 seconds) |
| Interpolation | RIFE v3.1 (neural network) |
| Upscaling | EDSR 2x (`eugenesiow/edsr-base`) |
| Final output | 24fps @ 1080×1920, looped to audio |
| VRAM | ~16GB |

## Pipeline

```
Static Image (1024x1792 or similar)
    ↓
Resize to 576×1024 (SVD-XT native)
    ↓
SVD-XT generates 25 frames @ 6fps (~4s)
    ↓
RIFE interpolates 6fps → 24fps (4x factor)
    ↓
EDSR upscales 2x → 1152×2048
    ↓
Resize to 1080×1920 (Lanczos)
    ↓
Loop video to match audio duration
    ↓
Final clip (24fps @ 1080×1920, synced to audio)
```

## Frame Interpolation: RIFE

RIFE (Real-Time Intermediate Flow Estimation) provides high-quality neural frame interpolation:

- Uses ncnn for GPU acceleration via Vulkan
- Produces smooth motion without artifacts
- Model: `rife-v3.1`

**Installation note**: Built from patched source to fix CMake compatibility.

## Parameters

| Parameter | Value | Description |
|-----------|-------|-------------|
| `motion_bucket_id` | 31 | Low motion for subtle animation (1-255) |
| `noise_aug_strength` | 0.02 | Minimal noise for stability |
| `min_guidance_scale` | 1.0 | Lower bound for CFG |
| `max_guidance_scale` | 3.0 | Upper bound for CFG |
| `num_inference_steps` | 25 | Denoising steps |

## Motion Types

Scripts include a `motion_type` field for parallax animation:

| Type | Description | Best For |
|------|-------------|----------|
| `push_in` | Slow zoom toward subject | Tension, focus |
| `pull_out` | Slow zoom away | Reveal, ending |
| `pan_left` | Horizontal pan left | Following action |
| `pan_right` | Horizontal pan right | Following action |
| `drift` | Subtle diagonal + zoom | Dialogue, ambient |

## Module Structure

```
cartoon_genai/
├── diffusion/
│   ├── __init__.py
│   ├── constants.py          # SVD-XT + RIFE settings
│   └── service.py            # Video generation
└── animate/
    ├── constants.py
    └── service.py            # Orchestrates clip generation
```

## Usage

```bash
# Generate all clips for episode
uv run cartoon animate generate -p my_project -e 1

# Generate specific scene clip
uv run cartoon animate generate -p my_project -e 1 -s 3
```

## Dependencies

```toml
dependencies = [
    "torch>=2.0",
    "diffusers>=0.25.0",
    "transformers>=4.40.0",
    "huggingface-hub>=0.20.0",
    "rife-ncnn-vulkan-python>=1.0.0",  # Built from source
    "super-image>=0.2.0",              # EDSR upscaling
]
```

## Alternative: Parallax Animation

For cases where AI video causes artifacts, parallax animation is available as a future alternative using depth estimation.
