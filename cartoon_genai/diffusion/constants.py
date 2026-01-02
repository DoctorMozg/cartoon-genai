from __future__ import annotations

MODEL_ID = "Disty0/Wan2.2-I2V-A14B-SDNQ-uint4-svd-r32"

FIXED_FRAMES = 80  # Always generate 80 frames (3.33s at 24fps)
OUTPUT_FPS = 24
OUTPUT_QUALITY = 10
NUM_INFERENCE_STEPS = 40
GUIDANCE_SCALE = 5.5  # Higher = follows prompt more strictly (less unwanted motion)

# Wan2.2 I2V-A14B at 480P (fits 24GB VRAM)
WIDTH = 480
HEIGHT = 832

# Final output resolution (9:16 4K vertical)
OUTPUT_WIDTH = 2160
OUTPUT_HEIGHT = 3840

# RIFE interpolation (always 4x to expand 2s → 8s)
RIFE_MODEL = "rife-v3.1"
FIXED_INTERPOLATION_FACTOR = 2  # Always 2x: 80 frames → 160 frames (3.33s → 6.66s)

# Upscaling (4x from 480x832 → 1920x3328, then Lanczos to 2160x3840)
UPSCALE_MODEL = "eugenesiow/edsr-base"
UPSCALE_FACTOR = 4

# Film grain (applied after upscale)
GRAIN_INTENSITY = 16
GRAIN_BLEND = 0.4

# Vignette (subtle edge darkening)
VIGNETTE_STRENGTH = 0.25
VIGNETTE_RADIUS = 1.2
