# Video Generation

## Overview

This module handles video clip generation from static images using **Wan2.2-Animate-14B** — a state-of-the-art image-to-video model with character animation capabilities.

## Current: Wan2.2-I2V-A14B-SDNQ (4-bit)

| Setting | Value |
|---------|-------|
| Model | [`Disty0/Wan2.2-I2V-A14B-SDNQ-uint4-svd-r32`](https://huggingface.co/Disty0/Wan2.2-I2V-A14B-SDNQ-uint4-svd-r32) |
| Architecture | MoE 4-bit quantized (SDNQ uint4 + SVD rank 32) |
| Native resolution | 480P (480×832) @ 24fps |
| Output framerate | 24fps |
| Frames | 25-81 (dynamic, based on audio duration) |
| License | Apache 2.0 |
| VRAM | ~16-20GB (fits RTX 4090) |

### Key Features

- **4-bit Quantization**: Significantly reduced VRAM usage
- **Consumer GPU Ready**: Runs on RTX 4090 with room to spare
- **Same Quality**: Based on I2V-A14B with minimal quality loss
- **SDNQ**: Uses SVD-based neural network quantization

## Pipeline

```
Static Image (1024x1792 or similar)
    ↓
Resize to 720×1280 (Wan2.2 native)
    ↓
Wan2.2-Animate generates ~81 frames @ 24fps (~3.4s)
    ↓
RIFE interpolates to smooth motion (optional, 2x factor)
    ↓
EDSR upscales 1.5x → 1080×1920 (Full HD vertical)
    ↓
Loop video to match audio duration
    ↓
Final clip (24fps @ 1080×1920, synced to audio)
```

## Post-Processing

### RIFE Frame Interpolation

RIFE (Real-Time Intermediate Flow Estimation) for smoother motion:

- Uses ncnn for GPU acceleration via Vulkan
- Model: `rife-v3.1`
- Optional 2x interpolation for complex motion scenes

### EDSR Upscaling

Upscale from 720P to 1080P vertical:

- Model: `eugenesiow/edsr-base`
- 1.5x scale: 720×1280 → 1080×1920

## Parameters

| Parameter | Value | Description |
|-----------|-------|-------------|
| `num_inference_steps` | 50 | Denoising steps |
| `guidance_scale` | 5.0 | CFG scale |
| `height` | 720 | Output height (480 or 720) |
| `width` | 1280 | Output width |
| `num_frames` | 81 | ~3.4 seconds at 24fps |

## Motion Types

Scripts include a `motion_type` field used in motion prompts:

| Type | Description | Best For |
|------|-------------|----------|
| `push_in` | Slow zoom toward subject | Tension, focus |
| `pull_out` | Slow zoom away | Reveal, ending |
| `pan_left` | Horizontal pan left | Following action |
| `pan_right` | Horizontal pan right | Following action |
| `drift` | Subtle diagonal + zoom | Dialogue, ambient |

Wan2.2-Animate uses the `motion_prompt` field from scripts to guide animation style.

## Module Structure

```
cartoon_genai/
├── diffusion/
│   ├── __init__.py
│   ├── constants.py          # Wan2.2 settings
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

## Installation

```bash
# Clone Wan2.2 repo for inference code
git clone https://github.com/Wan-Video/Wan2.2.git

# Install dependencies (torch >= 2.4.0 required)
pip install -r requirements.txt
```

## Dependencies

```toml
dependencies = [
    "torch>=2.4.0",
    "diffusers>=0.30.0",
    "transformers>=4.40.0",
    "huggingface-hub>=0.20.0",
    "flash-attn>=2.0.0",
    "rife-ncnn-vulkan-python>=1.0.0",  # Frame interpolation
    "super-image>=0.2.0",              # EDSR upscaling
]
```

## GPU Memory Optimization

For single GPU with limited VRAM:

```bash
--offload_model True --convert_model_dtype
```

For multi-GPU (FSDP + Ulysses):

```bash
--ulysses_size 4 --dit_fsdp --t5_fsdp
```

## Alternative Models

| Model | VRAM | Quality | Speed |
|-------|------|---------|-------|
| **TI2V-5B** (current) | ~16-20GB | Good | Fast |
| I2V-A14B | ~24-80GB | Best | Slow |
| SVD-XT (fallback) | ~16GB | Basic | Fast |
