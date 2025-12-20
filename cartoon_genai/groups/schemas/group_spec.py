from __future__ import annotations

from pydantic import BaseModel, Field


class CharacterSpec(BaseModel):
    id: str = Field(description="Unique snake_case identifier")
    name: str = Field(description="Display name")
    description: str = Field(description="Character description, under 50 words")
    visual_prompt: str = Field(description="Image generation prompt, under 30 words")


class LocationSpec(BaseModel):
    id: str = Field(description="Unique snake_case identifier")
    name: str = Field(description="Display name")
    description: str = Field(description="Location description, under 50 words")
    visual_prompt: str = Field(description="Image generation prompt, under 30 words")


class BackstorySpec(BaseModel):
    setting: str = Field(description="Physical location of the story")
    era: str = Field(description="Time period")
    tone: str = Field(description="Mood and atmosphere")
    premise: str = Field(description="Core story concept")


class StyleSpec(BaseModel):
    art_direction: str = Field(description="Visual style description")
    color_palette: str = Field(description="Color scheme")


class NarratorSpec(BaseModel):
    voice_id: str | None = Field(default=None, description="ElevenLabs voice ID")


class GroupSpec(BaseModel):
    id: str = Field(description="Unique snake_case identifier for the group")
    name: str = Field(description="Display name for the group")
    backstory: BackstorySpec
    style: StyleSpec
    characters: list[CharacterSpec]
    locations: list[LocationSpec]
    narrator: NarratorSpec | None = None

