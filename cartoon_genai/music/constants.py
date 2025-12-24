from __future__ import annotations

MODEL_ID = "facebook/musicgen-large"
MODEL_MEDIUM_ID = "facebook/musicgen-medium"
MODEL_SMALL_ID = "facebook/musicgen-small"

SAMPLE_RATE = 32000
MAX_GENERATION_SECONDS = 22
CROSSFADE_MS = 3000
FADE_IN_MS = 500
FADE_OUT_MS = 1000

MUSIC_FILENAME = "background_music.wav"
DEFAULT_DURATION_SECONDS = 90

GENERATION_PARAMS = {
    "temperature": 1.0,
    "top_k": 250,
    "top_p": 0.0,
}

