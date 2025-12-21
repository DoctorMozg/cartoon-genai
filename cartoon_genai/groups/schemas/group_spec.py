from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class CharacterVoiceSettingsSpec(BaseModel):
    stability: float | None = Field(
        default=None,
        description="MUST be 0.0, 0.5, or 1.0. Creative=0.0, Natural=0.5, Robust=1.0",
    )
    style: float | None = Field(
        default=None,
        description="0-1, higher=emotional. Stoic ~0.3, dramatic ~0.7",
    )


class CharacterSpec(BaseModel):
    id: str = Field(description="Unique snake_case identifier")
    name: str = Field(description="Display name")
    description: str = Field(description="Character description, under 50 words")
    visual_prompt: str = Field(
        description="Distinctive portrait: face/expression, unique features, signature "
        "elements, posture, lighting. Make instantly recognizable. 20-30 words."
    )
    signature: str = Field(
        description="Instant recognition trait, e.g. 'Lights cigarette when lying'"
    )
    want: str = Field(description="Conscious goal - what they pursue")
    need: str = Field(
        description="Must learn - conflicts with want, drives transformation"
    )
    voice_id: str | None = Field(
        default=None, description="ElevenLabs voice ID from available voices list"
    )
    voice_settings: CharacterVoiceSettingsSpec | None = Field(
        default=None, description="Per-character voice tuning"
    )


class LocationSpec(BaseModel):
    id: str = Field(description="Unique snake_case identifier")
    name: str = Field(description="Display name")
    description: str = Field(description="Location description, under 50 words")
    visual_prompt: str = Field(description="Image generation prompt, under 30 words")
    ambient_prompt: str = Field(
        description="Background ambient sound, e.g. 'rain on windows, distant traffic'"
    )


class BackstorySpec(BaseModel):
    setting: str = Field(description="Physical location of the story")
    era: str = Field(description="Time period")
    tone: str = Field(description="Mood and atmosphere")
    premise: str = Field(description="Core story concept")


class StyleSpec(BaseModel):
    art_direction: str = Field(description="Visual style description")
    color_palette: str = Field(description="Color scheme")
    mood_reference: str = Field(
        description="Overall mood/atmosphere image. Describe cinematic lighting, "
        "color grading, artistic style. Abstract scene with no subjects. 30-50 words."
    )
    character_reference: str = Field(
        description="Neutral portrait with VISIBLE FACE. Describe lighting (Rembrandt, "
        "split, etc), rendering style, color grading. Say 'person' not specific type. "
        "NO costume, uniform, props, or character archetype."
    )
    location_reference: str = Field(
        description="Generic environment mood. Describe atmosphere, lighting, "
        "textures. Say 'interior' or 'street'. NO specific place or landmarks."
    )
    recraft_style: str = Field(
        description="One of: realistic_image, digital_illustration, vector_illustration"
    )
    recraft_substyle: str | None = Field(
        default=None,
        description="Substyle matching the style. See available options in prompt.",
    )


class NarratorSpec(BaseModel):
    voice_id: str | None = Field(default=None, description="ElevenLabs voice ID")


class ThemeSpec(BaseModel):
    question: str = Field(description="Thematic question the story explores")
    answer: str = Field(description="The story's perspective on the question")


class POVSpec(BaseModel):
    character_id: str = Field(description="ID of the POV character")
    mode: Literal["limited", "omniscient"] = Field(
        description="Narrative perspective mode"
    )
    dramatic_irony: list[str] = Field(
        default_factory=list,
        description="Things audience knows but POV character doesn't",
    )


class MotifSpec(BaseModel):
    verbal: list[str] = Field(default_factory=list, description="Recurring phrases")
    visual: list[str] = Field(
        default_factory=list, description="Recurring visual symbols"
    )


class GroupSpec(BaseModel):
    id: str = Field(description="Unique snake_case identifier for the group")
    name: str = Field(description="Display name for the group")
    mode: Literal["serial", "standalone"] = Field(description="Story mode")
    central_question: str = Field(description="The driving plot question")
    theme: ThemeSpec
    pov: POVSpec
    backstory: BackstorySpec
    style: StyleSpec
    characters: list[CharacterSpec]
    locations: list[LocationSpec]
    motifs: MotifSpec | None = None
    narrator: NarratorSpec | None = None
    music_prompt: str = Field(
        description="Background music style, e.g. 'slow jazz piano, noir film score'"
    )
