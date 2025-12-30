from __future__ import annotations

from pydantic import BaseModel, Field


class SubtitleStyle(BaseModel):
    background: str = Field(default="#1E1E1ECC")
    text_color: str = Field(default="#FFFFFF")
    name_color: str = Field(default="#888888")


GUEST_SUBTITLE_STYLE = SubtitleStyle(
    background="#2E2E2E99",
    text_color="#CCCCCC",
    name_color="#666666",
)

NARRATOR_SUBTITLE_STYLE = SubtitleStyle(
    background="#0A0A0A99",
    text_color="#FFD700",
    name_color="#888888",
)

EFFECT_SUBTITLE_STYLE = SubtitleStyle(
    background="#1A1A1ACC",
    text_color="#FF6B6B",
    name_color="#888888",
)
