from __future__ import annotations

BASE_MODEL_ID = "black-forest-labs/FLUX.1-dev"

# IP-Adapter configuration (InstantX)
IP_ADAPTER_REPO = "InstantX/FLUX.1-dev-IP-Adapter"
IP_ADAPTER_WEIGHT = "ip-adapter.bin"
IP_ADAPTER_IMAGE_ENCODER = "google/siglip-so400m-patch14-384"
IP_ADAPTER_NUM_TOKENS = 128

NUM_INFERENCE_STEPS = 28
GUIDANCE_SCALE = 3.5

# Separate scales for style and character references
# Character is stronger to maintain identity, style is subtle for mood/colors
IP_ADAPTER_STYLE_SCALE = 0.2
IP_ADAPTER_CHARACTER_SCALE = 0.65

DEFAULT_WIDTH = 832
DEFAULT_HEIGHT = 1472
