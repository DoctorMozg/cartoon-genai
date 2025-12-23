from __future__ import annotations

# Cinematic noir aesthetic
LEONARDO_MODEL_KINO = "aa77f04e-3eec-4034-9c07-d0f619684628"
# Tighter prompt control
LEONARDO_MODEL_PHOENIX = "de7d3faf-762f-48e0-b3b7-9d0ac3a3fcf3"

LEONARDO_MODEL_ID = LEONARDO_MODEL_PHOENIX

# Leonardo standard sizes (must be multiples of 8)
LEONARDO_SIZE_VERTICAL = (832, 1216)  # ~9:16
LEONARDO_SIZE_SQUARE = (1024, 1024)
LEONARDO_SIZE_HORIZONTAL = (1216, 832)  # ~16:9

# ControlNet preprocessor IDs for Kino XL (SDXL-based)
KINO_STYLE_REFERENCE_ID = 67
KINO_CHARACTER_REFERENCE_ID = 133

# ControlNet preprocessor IDs for Phoenix
PHOENIX_STYLE_REFERENCE_ID = 166
PHOENIX_CHARACTER_REFERENCE_ID = 397

# Reference strength: "Low", "Mid", "High", "Ultra", "Max"
# Lower = less influence from reference images
STYLE_REFERENCE_STRENGTH = "Low"
CHARACTER_REFERENCE_STRENGTH = "Low"

# Optional: numeric weight (0.0-1.0) for finer control
# Set to None to use strengthType only
STYLE_REFERENCE_WEIGHT = 0.2
CHARACTER_REFERENCE_WEIGHT = 0.4
