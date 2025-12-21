from __future__ import annotations

import logging
from pathlib import Path

import yaml
from pydantic import BaseModel

from cartoon_genai.commons.elevenlabs import Voice
from cartoon_genai.settings import settings

logger = logging.getLogger(__name__)

VOICES_FILE = "voices.yaml"


class VoiceLibrary(BaseModel):
    voices: list[Voice]


def get_voices_path() -> Path:
    return Path(settings.library_path) / VOICES_FILE


def save_voices(voices: list[Voice]) -> Path:
    path = get_voices_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    library = VoiceLibrary(voices=voices)
    data = library.model_dump()

    path.write_text(yaml.dump(data, default_flow_style=False, allow_unicode=True))
    logger.info("Saved %d voices to %s", len(voices), path)

    return path


def load_voices() -> list[Voice]:
    path = get_voices_path()

    if not path.exists():
        logger.warning("Voices file not found: %s", path)
        return []

    data = yaml.safe_load(path.read_text())
    library = VoiceLibrary(**data)

    logger.info("Loaded %d voices from %s", len(library.voices), path)
    return library.voices

