from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

TensionLevel = Literal["very_low", "low", "medium", "high", "very_high", "peak"]


class GuestCharacterSpec(BaseModel):
    id: str = Field(description="Unique snake_case identifier")
    name: str = Field(description="Display name")
    description: str = Field(description="Brief character description")
    visual_prompt: str = Field(description="Visual description for image generation")
    voice_id: str = Field(description="Voice ID from available voices")


class EpisodePlanSpec(BaseModel):
    number: int = Field(description="Episode number starting from 1")
    title: str = Field(description="Episode title, compelling and descriptive")
    purpose: str = Field(description="What this episode accomplishes in the arc")
    cliffhanger: str | None = Field(
        default=None, description="How episode ends (null for finale)"
    )
    tension: TensionLevel = Field(description="Tension level for this episode")
    secrets_revealed: list[str] = Field(
        default_factory=list, description="Secret IDs revealed this episode"
    )
    character_focus: str = Field(description="Character ID whose arc advances")
    guests: list[str] = Field(
        default_factory=list,
        description="Guest character IDs appearing in this episode",
    )


class CharacterArcSpec(BaseModel):
    character_id: str = Field(description="Character ID from group")
    start: str = Field(description="Character state at series beginning")
    midpoint: str = Field(description="Character state at series midpoint")
    end: str = Field(description="Character state at series end")
    transformation: str = Field(description="Summary of want → need journey")


class SecretSpec(BaseModel):
    id: str = Field(description="Unique snake_case identifier for the secret")
    description: str = Field(description="What the secret is")
    revealed_in: int = Field(description="Episode number when revealed")
    known_by: list[str] = Field(description="Character IDs or 'audience' who know")


class ArcPhaseSpec(BaseModel):
    name: str = Field(description="Phase name: setup, development, resolution")
    purpose: str = Field(description="What this phase accomplishes")
    episodes: list[int] = Field(description="Episode numbers in this phase")


class FaceSlpSpec(BaseModel):
    episode: int = Field(description="Episode number where payoff happens")
    setup_starts: int = Field(description="Episode where tension began building")
    target: str = Field(description="Who/what the tension is directed at")
    buildup: str = Field(description="What tension has been accumulating")
    payoff: str = Field(description="The cathartic moment that releases tension")


class SeriesPlanSpec(BaseModel):
    title: str = Field(description="Series title")
    genre: str | None = Field(
        default=None, description="Genre ID from available genres"
    )
    episode_count: int = Field(ge=2, le=12, description="Number of episodes")
    arc_phases: list[ArcPhaseSpec] = Field(description="Three-phase arc structure")
    episodes: list[EpisodePlanSpec] = Field(description="Episode breakdown")
    character_arcs: list[CharacterArcSpec] = Field(description="Character journeys")
    secrets: list[SecretSpec] = Field(
        default_factory=list, description="Secrets and revelation timing"
    )
    guest_characters: list[GuestCharacterSpec] = Field(
        default_factory=list,
        description="Optional recurring characters not in main group",
    )
    face_slaps: list[FaceSlpSpec] = Field(
        default_factory=list,
        description="Cathartic payoff moments planned across the series",
    )
