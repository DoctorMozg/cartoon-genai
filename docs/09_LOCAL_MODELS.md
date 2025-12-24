# Local Models Migration Plan

## Overview

Migrate from cloud APIs to local Hugging Face models for cost-free, offline-capable generation. Keep ElevenLabs for TTS (voice quality is hard to match locally).

## Current vs Target Architecture

| Component | Current (Cloud) | Target (Local) | Keep Cloud? |
|-----------|-----------------|----------------|-------------|
| Video | SVD-XT + RIFE | Parallax Animation | No (local) |
| Upscaling | ✅ EDSR (super-image) | ✅ Done | No (local) |
| Images | Recraft API | Flux.1-dev | No |
| Music | ElevenLabs SFX | MusicGen-Large | No |
| SFX | ElevenLabs SFX | AudioLDM 2 | No |
| TTS | ElevenLabs TTS | ElevenLabs TTS | **Yes** |

## Hardware Requirements

| Model | VRAM | Disk | Notes |
|-------|------|------|-------|
| SVD-XT | 16GB | 10GB | ✅ Implemented - Video generation |
| RIFE v3.1 | 2GB | 50MB | ✅ Implemented - Frame interpolation |
| EDSR | 2GB | 50MB | ✅ Implemented - Video upscaling |
| Depth-Anything V2 | 4GB | 1GB | Depth estimation for parallax |
| Flux.1-dev | 24GB | 24GB | State-of-art images |
| MusicGen-Large | 8GB | 4GB | Can run alongside Flux |
| AudioLDM 2 | 8GB | 3GB | Can run alongside Flux |

**Total disk**: ~42GB for all models

## Phase 1: Image Generation (Replace Recraft)

### Model: Flux.1-dev

Best quality image model available. Handles complex prompts, consistent style.

```
cartoon_genai/
├── image_gen/                    # NEW
│   ├── __init__.py
│   ├── constants.py
│   └── service.py
├── scenes/
│   └── service.py               # UPDATE: Use image_gen
└── groups/
    └── service.py               # UPDATE: Use image_gen
```

### image_gen/constants.py

```python
from __future__ import annotations

MODEL_ID = "black-forest-labs/FLUX.1-dev"
DEFAULT_STEPS = 28
DEFAULT_GUIDANCE = 3.5
DEFAULT_WIDTH = 768
DEFAULT_HEIGHT = 1280  # Vertical for shorts
```

### image_gen/service.py

```python
from __future__ import annotations

import logging
from pathlib import Path

import torch
from diffusers import FluxPipeline

from cartoon_genai.image_gen.constants import (
    DEFAULT_GUIDANCE,
    DEFAULT_HEIGHT,
    DEFAULT_STEPS,
    DEFAULT_WIDTH,
    MODEL_ID,
)

logger = logging.getLogger(__name__)

_pipeline: FluxPipeline | None = None


def _get_pipeline() -> FluxPipeline:
    global _pipeline
    if _pipeline is None:
        logger.info("Loading Flux.1-dev model...")
        _pipeline = FluxPipeline.from_pretrained(
            MODEL_ID,
            torch_dtype=torch.bfloat16,
        )
        _pipeline.enable_sequential_cpu_offload()
        logger.info("Flux model ready")
    return _pipeline


def generate_image(
    prompt: str,
    output_path: Path,
    negative_prompt: str | None = None,
    width: int = DEFAULT_WIDTH,
    height: int = DEFAULT_HEIGHT,
    seed: int = 42,
) -> Path:
    logger.info("Generating image: %s", prompt[:50])

    pipe = _get_pipeline()

    image = pipe(
        prompt=prompt,
        height=height,
        width=width,
        guidance_scale=DEFAULT_GUIDANCE,
        num_inference_steps=DEFAULT_STEPS,
        generator=torch.Generator("cuda").manual_seed(seed),
    ).images[0]

    image.save(output_path)
    logger.info("Saved image: %s", output_path)

    return output_path
```

### Migration

1. Create `image_gen/` module
2. Update `scenes/service.py` to use local generation
3. Update `groups/service.py` to use local generation
4. Remove `commons/recraft.py`
5. Remove `recraft` from settings and dependencies

## Phase 2: Music Generation (Replace ElevenLabs Music)

### Model: MusicGen-Large

Meta's music generation model. Excellent for background music.

```
cartoon_genai/
├── music_gen/                    # NEW
│   ├── __init__.py
│   ├── constants.py
│   └── service.py
└── audio/
    └── service.py               # UPDATE: Use music_gen
```

### music_gen/constants.py

```python
from __future__ import annotations

MODEL_ID = "facebook/musicgen-large"
MAX_TOKENS = 1500  # ~30 seconds
SAMPLE_RATE = 32000
```

### music_gen/service.py

```python
from __future__ import annotations

import logging
from pathlib import Path

import scipy.io.wavfile as wavfile
import torch
from transformers import AutoProcessor, MusicgenForConditionalGeneration

from cartoon_genai.music_gen.constants import MAX_TOKENS, MODEL_ID, SAMPLE_RATE

logger = logging.getLogger(__name__)

_model = None
_processor = None


def _load_model():
    global _model, _processor
    if _model is None:
        logger.info("Loading MusicGen-Large model...")
        _processor = AutoProcessor.from_pretrained(MODEL_ID)
        _model = MusicgenForConditionalGeneration.from_pretrained(MODEL_ID)
        _model.to("cuda")
        logger.info("MusicGen model ready")
    return _model, _processor


def generate_music(
    prompt: str,
    output_path: Path,
    duration_seconds: float = 30.0,
) -> Path:
    logger.info("Generating music: %s", prompt[:50])

    model, processor = _load_model()

    # Calculate tokens for duration (roughly 50 tokens/second)
    max_tokens = min(int(duration_seconds * 50), MAX_TOKENS)

    inputs = processor(text=[prompt], padding=True, return_tensors="pt").to("cuda")

    audio_values = model.generate(**inputs, max_new_tokens=max_tokens)
    audio = audio_values[0, 0].cpu().numpy()

    wavfile.write(str(output_path), SAMPLE_RATE, audio)
    logger.info("Saved music: %s (%.1fs)", output_path, len(audio) / SAMPLE_RATE)

    return output_path
```

### Migration

1. Create `music_gen/` module
2. Update `audio/service.py` `generate_episode_music()` to use MusicGen
3. Remove ElevenLabs music generation code

## Phase 3: SFX Generation (Replace ElevenLabs SFX)

### Model: AudioLDM 2

Text-to-audio model excellent for sound effects.

```
cartoon_genai/
├── sfx_gen/                      # NEW
│   ├── __init__.py
│   ├── constants.py
│   └── service.py
└── audio/
    └── service.py               # UPDATE: Use sfx_gen
```

### sfx_gen/constants.py

```python
from __future__ import annotations

MODEL_ID = "cvssp/audioldm2-large"
SAMPLE_RATE = 16000
DEFAULT_STEPS = 50
DEFAULT_GUIDANCE = 3.5
```

### sfx_gen/service.py

```python
from __future__ import annotations

import logging
from pathlib import Path

import scipy.io.wavfile as wavfile
import torch
from diffusers import AudioLDM2Pipeline

from cartoon_genai.sfx_gen.constants import (
    DEFAULT_GUIDANCE,
    DEFAULT_STEPS,
    MODEL_ID,
    SAMPLE_RATE,
)

logger = logging.getLogger(__name__)

_pipeline: AudioLDM2Pipeline | None = None


def _get_pipeline() -> AudioLDM2Pipeline:
    global _pipeline
    if _pipeline is None:
        logger.info("Loading AudioLDM 2 model...")
        _pipeline = AudioLDM2Pipeline.from_pretrained(
            MODEL_ID,
            torch_dtype=torch.float16,
        )
        _pipeline.to("cuda")
        logger.info("AudioLDM 2 model ready")
    return _pipeline


def generate_sfx(
    prompt: str,
    output_path: Path,
    duration_seconds: float = 5.0,
) -> Path:
    logger.info("Generating SFX: %s", prompt[:50])

    pipe = _get_pipeline()

    audio = pipe(
        prompt=prompt,
        num_inference_steps=DEFAULT_STEPS,
        audio_length_in_s=duration_seconds,
        guidance_scale=DEFAULT_GUIDANCE,
    ).audios[0]

    wavfile.write(str(output_path), SAMPLE_RATE, audio)
    logger.info("Saved SFX: %s (%.1fs)", output_path, duration_seconds)

    return output_path
```

### Migration

1. Create `sfx_gen/` module
2. Update `audio/service.py` to use AudioLDM 2 for SFX
3. Keep ElevenLabs for TTS only
4. Update `commons/elevenlabs.py` to remove SFX methods

## Phase 4: Parallax Animation (Replace AI Video)

### Model: Depth-Anything V2

Depth estimation for parallax effect. See `docs/08_DIFFUSION.md` for full implementation.

```
cartoon_genai/
├── parallax/                     # NEW
│   ├── __init__.py
│   ├── constants.py
│   ├── depth.py                  # Depth estimation
│   └── service.py                # Parallax video generation
└── animate/
    └── service.py               # UPDATE: Use parallax
```

**Why parallax over AI video:**
- No face distortion or artifacts
- Instant generation (~2s vs ~60s)
- Deterministic results
- Professional motion comic aesthetic
- Much lower VRAM (4GB vs 24GB)

### Migration

1. Create `parallax/` module
2. Update `animate/service.py` to call `parallax.generate_parallax_video()`
3. Remove `diffusion/` module (CogVideoX no longer needed)

## Phase 5: Quality Enhancements

### 5a. EDSR — Video Frame Upscaling ✅ IMPLEMENTED

Upscale video frames 2x for Full HD output using neural network.

**Status**: Integrated into `diffusion/service.py`

```
cartoon_genai/
└── diffusion/
    ├── constants.py              # UPSCALE_MODEL, UPSCALE_FACTOR
    └── service.py                # _upscale_frames() using EDSR
```

#### Constants (in diffusion/constants.py)

```python
UPSCALE_MODEL = "eugenesiow/edsr-base"
UPSCALE_FACTOR = 2
OUTPUT_WIDTH = 1080
OUTPUT_HEIGHT = 1920
```

#### Implementation (in diffusion/service.py)

```python
from super_image import EdsrModel, ImageLoader

_upscaler = None

def _get_upscaler():
    global _upscaler
    if _upscaler is None:
        _upscaler = EdsrModel.from_pretrained(UPSCALE_MODEL, scale=UPSCALE_FACTOR)
    return _upscaler

def _tensor_to_pil(tensor: torch.Tensor) -> Image.Image:
    tensor = tensor.squeeze(0).clamp(0, 1)
    tensor = (tensor.permute(1, 2, 0) * 255).cpu().numpy().astype("uint8")
    return Image.fromarray(tensor)

def _upscale_frame(frame: Image.Image) -> Image.Image:
    upscaler = _get_upscaler()
    inputs = ImageLoader.load_image(frame)
    with torch.no_grad():
        preds = upscaler(inputs)
    return _tensor_to_pil(preds)

def _upscale_frames(frames: list[Image.Image]) -> list[Image.Image]:
    upscaled = []
    for frame in frames:
        up_frame = _upscale_frame(frame)
        up_frame = up_frame.resize((OUTPUT_WIDTH, OUTPUT_HEIGHT), Image.LANCZOS)
        upscaled.append(up_frame)
    return upscaled
```

**Pipeline**: 576×1024 → EDSR 2x → 1152×2048 → Lanczos resize → 1080×1920

### 5b. IP-Adapter — Character Consistency

Maintain consistent character appearance across all scenes.

```
cartoon_genai/
└── image_gen/
    └── service.py               # UPDATE: Add IP-Adapter support
```

#### Updated image_gen/service.py (with IP-Adapter)

```python
from diffusers import FluxPipeline
from transformers import CLIPVisionModelWithProjection

# Add to generate_image function:
def generate_image_with_reference(
    prompt: str,
    output_path: Path,
    reference_image: Path | None = None,  # Character reference
    reference_strength: float = 0.6,
) -> Path:
    pipe = _get_pipeline()

    if reference_image:
        # Load IP-Adapter for face/style consistency
        pipe.load_ip_adapter(
            "h94/IP-Adapter-FaceID",
            subfolder="models",
            weight_name="ip-adapter-faceid_sd15.bin",
        )
        pipe.set_ip_adapter_scale(reference_strength)

    # ... rest of generation
```

**Impact**: Characters look identical across all scenes.

## Updated Dependencies

```toml
# pyproject.toml
dependencies = [
    # Core
    "pydantic-ai>=1.36.0",
    "anthropic>=0.40.0",
    "jinja2>=3.1.0",
    "pyyaml>=6.0.0",
    "httpx>=0.28.0",
    "pydantic>=2.12.5",
    "pydantic-settings>=2.12.0",

    # Audio/Video
    "elevenlabs>=2.27.0",      # TTS only
    "pydub>=0.25.1",
    "audioop-lts>=0.2.2",
    "moviepy>=2.2.1",

    # Local AI - Video (✅ Implemented)
    "torch>=2.0",
    "diffusers>=0.30.0",
    "transformers>=4.40.0",
    "accelerate>=0.30.0",
    "safetensors>=0.4.0",
    "imageio[ffmpeg]>=2.33.0",
    "rife-ncnn-vulkan-python",  # Frame interpolation (built from source)
    "super-image>=0.2.0",       # EDSR upscaling

    # Future - Images
    # "flux" or diffusers FluxPipeline

    # Future - Audio
    "scipy>=1.12.0",            # For MusicGen/AudioLDM output
]
```

## Final Module Structure

```
cartoon_genai/
├── parallax/           # Video: Depth-based parallax animation
├── image_gen/          # Images: Flux.1-dev
├── music_gen/          # Music: MusicGen-Large
├── sfx_gen/            # SFX: AudioLDM 2
├── upscale/            # Upscaling: Real-ESRGAN
├── audio/              # TTS: ElevenLabs (kept)
└── commons/
    ├── anthropic.py    # LLM (kept)
    └── elevenlabs.py   # TTS only (simplified)
```

## Files to Delete

- `diffusion/` — replaced by `parallax/` (parallax animation)
- `commons/recraft.py` — replaced by `image_gen/`
- `commons/runway.py` — ✅ already deleted


## Settings Cleanup

```python
# settings.py (after migration)
class Settings(BaseSettings):
    log_level: str = "INFO"

    # LLM (keep)
    anthropic_api_key: str
    anthropic_model: str = "claude-opus-4-5-20251101"

    # TTS (keep)
    elevenlabs_api_key: str
    elevenlabs_model: str = "eleven_multilingual_v2"

    # Paths
    library_path: str = "./library"
    output_path: str = "./output"

    # Removed: recraft_api_key, recraft_base_url
```

## Migration Timeline

| Phase | Component | Effort | Dependencies |
|-------|-----------|--------|--------------|
| Phase 1 | Images (Flux) | 2-3 hours | Download 24GB model |
| Phase 2 | Music (MusicGen) | 1-2 hours | Download 4GB model |
| Phase 3 | SFX (AudioLDM) | 1-2 hours | Download 3GB model |
| Phase 4 | Parallax (Depth-Anything) | 2-3 hours | Download 1GB model |
| Phase 5a | Upscaling (Real-ESRGAN) | 1 hour | Download 64MB model |
| Phase 5b | Character consistency (IP-Adapter) | 2 hours | Download 1GB adapter |
| Cleanup | Remove Recraft, diffusion/ | 30 min | After migrations |

## Cost Comparison

| Service | Before (per episode) | After |
|---------|---------------------|-------|
| Runway | $2-5 | $0 |
| Recraft | $0.50-2 | $0 |
| ElevenLabs SFX | $0.50-1 | $0 |
| ElevenLabs Music | $0.20-0.50 | $0 |
| ElevenLabs TTS | $0.10-0.30 | $0.10-0.30 |
| **Total** | **$3-9** | **$0.10-0.30** |

## Enhanced Pipeline Flow

```
Current:
  Image (Recraft) → Video (CogVideoX) → Export

Target:
  Image (Flux)
    → Upscale (Real-ESRGAN, 2x)
    → Depth Map (Depth-Anything V2)
    → Parallax Animation (24fps, no interpolation needed)
    → Export

  Audio:
    TTS (ElevenLabs) + Music (MusicGen) + SFX (AudioLDM 2) → Mix
```

## Manual Installation: rife-ncnn-vulkan-python

The RIFE frame interpolation library requires manual installation from source due to CMake
compatibility issues with Python 3.13. Pre-built wheels are not available.

### Prerequisites

```bash
# Ubuntu/Debian
sudo apt install cmake ninja-build swig libvulkan-dev

# Fedora
sudo dnf install cmake ninja-build swig vulkan-devel
```

### Installation Steps

```bash
# Clone with submodules
cd /tmp
git clone --recursive https://github.com/ArchieMeng/rife-ncnn-vulkan-python.git

# From the project directory, install build deps and build
cd /path/to/cartoon-genai
uv pip install cmake-build-extension ninja setuptools-scm

# Build and install with CMake policy workaround
CMAKE_POLICY_VERSION_MINIMUM=3.5 uv pip install /tmp/rife-ncnn-vulkan-python --no-build-isolation
```

### Verify Installation

```python
from rife_ncnn_vulkan_python import Rife
rife = Rife(gpuid=0)
print("RIFE loaded successfully")
```

### Troubleshooting

| Error | Solution |
|-------|----------|
| `No module named 'cmake_build_extension'` | `pip install cmake-build-extension` |
| `Vulkan not found` | Install Vulkan SDK: `sudo apt install libvulkan-dev` |
| `SWIG not found` | Install SWIG: `sudo apt install swig` |
| CMake version error | Use `CMAKE_POLICY_VERSION_MINIMUM=3.5` env var |

## Notes

- **Memory management**: Only one large model loads at a time (unload previous before loading next)
- **First run**: Each model downloads automatically on first use
- **Quality**: Local models match or exceed cloud quality for most use cases
- **TTS exception**: ElevenLabs TTS remains because voice quality and expressiveness are critical for the final product
- **Parallax advantage**: No frame interpolation needed — parallax generates native 24fps directly
- **No face distortion**: Parallax preserves original image quality, no AI artifacts
