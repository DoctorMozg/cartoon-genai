from __future__ import annotations

import logging
from pathlib import Path

import yaml

from cartoon_genai.sfx.constants import SFX_LIBRARY_FILE
from cartoon_genai.sfx.schemas import SfxLibrary

logger = logging.getLogger(__name__)

LIBRARY_DIR = Path("library")


def get_sfx_library_path(library_id: str) -> Path:
    return LIBRARY_DIR / library_id / SFX_LIBRARY_FILE


def load_sfx_library(library_id: str) -> SfxLibrary:
    path = get_sfx_library_path(library_id)
    logger.info("Loading SFX library from: %s", path)

    if not path.exists():
        msg = f"SFX library not found: {path}"
        raise FileNotFoundError(msg)

    data = yaml.safe_load(path.read_text())
    library = SfxLibrary.model_validate(data)
    logger.debug(
        "SFX library loaded: %s (%d effects)", library.name, len(library.effects)
    )
    return library


def save_sfx_library(library: SfxLibrary) -> Path:
    path = get_sfx_library_path(library.id)
    path.parent.mkdir(parents=True, exist_ok=True)

    data = library.model_dump(exclude_none=True)
    path.write_text(yaml.dump(data, allow_unicode=True, sort_keys=False))
    logger.info("Saved SFX library: %s", path)
    return path


def list_sfx_libraries() -> list[str]:
    if not LIBRARY_DIR.exists():
        return []

    libraries = [
        folder.name
        for folder in LIBRARY_DIR.iterdir()
        if folder.is_dir() and (folder / SFX_LIBRARY_FILE).exists()
    ]
    return sorted(libraries)
