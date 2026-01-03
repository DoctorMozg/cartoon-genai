from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from cartoon_genai.project.schemas.story_bible import FaceSlap

TensionLevel = Literal["very_low", "low", "medium", "high", "very_high", "peak"]


class GuestCharacter(BaseModel):
    id: str
    name: str
    description: str
    visual_prompt: str
    voice_id: str
    image: str | None = None


class EpisodePlan(BaseModel):
    number: int
    title: str
    purpose: str
    cliffhanger: str | None = None
    tension: TensionLevel
    secrets_revealed: list[str] = []
    character_focus: str
    guests: list[str] = Field(default_factory=list, description="Guest character IDs")


class CharacterArc(BaseModel):
    start: str
    midpoint: str
    end: str
    transformation: str


class Secret(BaseModel):
    id: str
    revealed_in: int
    known_by: list[str]


class ArcPhase(BaseModel):
    purpose: str
    episodes: list[int]


class TensionPoint(BaseModel):
    episode: int
    tension: TensionLevel


class SeriesPlan(BaseModel):
    group: str
    title: str
    genre: str | None = None
    initial_prompt: str | None = None
    episode_count: int = Field(ge=2, le=12)
    arc: dict[str, ArcPhase]
    episodes: list[EpisodePlan]
    character_arcs: dict[str, CharacterArc]
    secrets: list[Secret] = []
    tension_wave: list[TensionPoint] = []
    guest_characters: list[GuestCharacter] = []
    face_slaps: list[FaceSlap] = []
