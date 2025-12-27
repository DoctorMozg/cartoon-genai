from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class Backstory(BaseModel):
    setting: str
    era: str
    tone: str
    premise: str


class Style(BaseModel):
    art_direction: str
    color_palette: str
    phoenix_style_uuid: str = Field(
        default="a5632c7c-ddbb-4e2f-ba34-8456ab3ac436",
        description="Phoenix preset style UUID for consistent visual style",
    )
    mood_reference: str
    character_reference: str
    location_reference: str
    mood_style_image: str | None = None
    character_style_image: str | None = None
    location_style_image: str | None = None


class CharacterVoiceSettings(BaseModel):
    stability: float | None = None  # ElevenLabs v3: 0.0, 0.5, or 1.0 only
    style: float | None = None


class SubtitleStyle(BaseModel):
    background: str = Field(default="#1E1E1ECC")
    text_color: str = Field(default="#FFFFFF")
    name_color: str = Field(default="#888888")


class Character(BaseModel):
    id: str
    name: str
    description: str
    visual_prompt: str
    signature: str
    want: str
    need: str
    speech_pattern: str | None = None
    voice_id: str | None = None
    voice_settings: CharacterVoiceSettings | None = None
    image: str | None = None
    subtitle_style: SubtitleStyle = Field(default_factory=SubtitleStyle)


class Location(BaseModel):
    id: str
    name: str
    description: str
    visual_prompt: str
    ambient_prompt: str | None = None
    image: str | None = None


class Narrator(BaseModel):
    voice_id: str | None = None


class Theme(BaseModel):
    question: str
    answer: str


class POV(BaseModel):
    character_id: str
    mode: Literal["limited", "omniscient"]
    dramatic_irony: list[str] = []


class Motif(BaseModel):
    verbal: list[str] = []
    visual: list[str] = []


class Relationship(BaseModel):
    from_character: str
    to_character: str
    dynamic: str
    tension: str


class GuestArchetype(BaseModel):
    id: str
    name: str
    description: str
    visual_prompt: str
    speech_pattern: str | None = None


class Group(BaseModel):
    id: str
    name: str
    mode: Literal["serial", "standalone"]
    central_question: str
    theme: Theme
    pov: POV
    backstory: Backstory
    style: Style
    characters: list[Character]
    relationships: list[Relationship] = []
    locations: list[Location]
    guest_archetypes: list[GuestArchetype] = []
    motifs: Motif | None = None
    narrator: Narrator | None = None
    music_prompt: str | None = None
    sfx_library: str | None = None
    guest_subtitle_style: SubtitleStyle = Field(default_factory=SubtitleStyle)
