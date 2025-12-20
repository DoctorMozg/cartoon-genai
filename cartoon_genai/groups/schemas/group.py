from __future__ import annotations

from pydantic import BaseModel


class Backstory(BaseModel):
    setting: str
    era: str
    tone: str
    premise: str


class Style(BaseModel):
    art_direction: str
    color_palette: str


class Character(BaseModel):
    id: str
    name: str
    description: str
    visual_prompt: str
    voice_id: str | None = None
    image: str | None = None


class Location(BaseModel):
    id: str
    name: str
    description: str
    visual_prompt: str
    image: str | None = None


class Narrator(BaseModel):
    voice_id: str | None = None


class Group(BaseModel):
    id: str
    name: str
    backstory: Backstory
    style: Style
    characters: list[Character]
    locations: list[Location]
    narrator: Narrator | None = None

