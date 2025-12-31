from __future__ import annotations

import logging
from pathlib import Path

import yaml
from pydantic import BaseModel

logger = logging.getLogger(__name__)

GENRES_FILE = Path("knowledge/genres.yaml")


class Genre(BaseModel):
    name: str
    description: str = ""
    mechanism: str
    core_loop: str
    emotional_beats: list[str] = []
    visual_style: str = ""
    tropes: list[str]


def load_genres() -> dict[str, Genre]:
    if not GENRES_FILE.exists():
        logger.warning("Genres file not found: %s", GENRES_FILE)
        return {}

    data = yaml.safe_load(GENRES_FILE.read_text())
    genres = {genre_id: Genre(**genre_data) for genre_id, genre_data in data.items()}

    logger.info("Loaded %d genres from %s", len(genres), GENRES_FILE)
    return genres


def get_genre(genre_id: str) -> Genre | None:
    genres = load_genres()
    genre = genres.get(genre_id)

    if not genre:
        logger.warning("Genre not found: %s", genre_id)
        return None

    return genre


def list_genre_ids() -> list[str]:
    return list(load_genres().keys())
