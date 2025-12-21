from __future__ import annotations

MODEL_ID = "stabilityai/stable-video-diffusion-img2vid-xt"
NUM_FRAMES = 25
SVD_FPS = 6
NUM_INFERENCE_STEPS = 25
MIN_GUIDANCE_SCALE = 1.0
MAX_GUIDANCE_SCALE = 3.0

# Motion intensity (0-1): lower = subtle, higher = dynamic
MOTION_BUCKET_ID = 31  # Low motion for subtle animation (range 1-255)

# SVD-XT native resolution (9:16)
WIDTH = 576
HEIGHT = 1024

# Final output resolution (9:16 Full HD)
OUTPUT_WIDTH = 1080
OUTPUT_HEIGHT = 1920

# Output settings
OUTPUT_FPS = 24
INTERPOLATION_FACTOR = 4  # 6fps * 4 = 24fps

# RIFE interpolation model
RIFE_MODEL = "rife-v3.1"

# Upscaling model (eugenesiow/edsr-base with 2x scale)
UPSCALE_MODEL = "eugenesiow/edsr-base"
UPSCALE_FACTOR = 2
