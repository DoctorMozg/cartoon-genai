from __future__ import annotations

BASE_MODEL_ID = "black-forest-labs/FLUX.1-dev"

# IP-Adapter configuration (InstantX)
IP_ADAPTER_REPO = "InstantX/FLUX.1-dev-IP-Adapter"
IP_ADAPTER_WEIGHT = "ip-adapter.bin"
IP_ADAPTER_IMAGE_ENCODER = "google/siglip-so400m-patch14-384"
IP_ADAPTER_NUM_TOKENS = 128

# Higher steps = better quality (diminishing returns after 40)
NUM_INFERENCE_STEPS = 35
# Higher guidance = stricter prompt following (3.5-7 recommended for Flux)
GUIDANCE_SCALE = 5.5

# Separate scales for style and character references
# Character is stronger to maintain identity, style is subtle for mood/colors
IP_ADAPTER_STYLE_SCALE = 0.2
IP_ADAPTER_CHARACTER_SCALE = 0.55

DEFAULT_WIDTH = 832
DEFAULT_HEIGHT = 1472
