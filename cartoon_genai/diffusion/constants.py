from __future__ import annotations

MODEL_ID = "stabilityai/stable-video-diffusion-img2vid-xt"
NUM_FRAMES = 25
SVD_FPS = 6
NUM_INFERENCE_STEPS = 25
MIN_GUIDANCE_SCALE = 1.0
MAX_GUIDANCE_SCALE = 3.0

# Motion intensity (0-1): lower = subtle, higher = dynamic
MOTION_BUCKET_ID = 80  # Low motion for subtle animation (range 1-255)

# Target dimensions for vertical shorts (9:16)
WIDTH = 576
HEIGHT = 1024

# Output settings
OUTPUT_FPS = 24
INTERPOLATION_FACTOR = 4  # 6fps * 4 = 24fps

# RIFE interpolation model
RIFE_MODEL = "rife-v3.1"
