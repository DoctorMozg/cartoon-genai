from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class OpenLoop(BaseModel):
    id: str
    description: str
    opened_in: int
    closes_in: int | None = None
    status: Literal["open", "closed"] = "open"


class OpenLoops(BaseModel):
    major: list[OpenLoop] = Field(default_factory=list)
    minor: list[OpenLoop] = Field(default_factory=list)


class IronyGap(BaseModel):
    id: str
    description: str
    audience_knows: bool = True
    protagonist_knows: bool = False
    reveal_planned: int | None = None


class FaceSlap(BaseModel):
    episode: int
    setup_starts: int
    target: str
    buildup: str
    payoff: str


class CharacterState(BaseModel):
    current_state: str
    relationship_changes: list[str] = Field(default_factory=list)


class EpisodeEvent(BaseModel):
    episode: int
    summary: str
    loops_opened: list[str] = Field(default_factory=list)
    loops_closed: list[str] = Field(default_factory=list)
    secrets_revealed: list[str] = Field(default_factory=list)


class StoryBible(BaseModel):
    project: str
    current_episode: int = 0
    open_loops: OpenLoops = Field(default_factory=OpenLoops)
    irony_gaps: list[IronyGap] = Field(default_factory=list)
    face_slaps: list[FaceSlap] = Field(default_factory=list)
    character_states: dict[str, CharacterState] = Field(default_factory=dict)
    episode_events: list[EpisodeEvent] = Field(default_factory=list)
    genre: str | None = None

    def get_face_slap(self, episode: int) -> FaceSlap | None:
        for fs in self.face_slaps:
            if fs.episode == episode:
                return fs
        return None

    def get_active_irony_gaps(self) -> list[IronyGap]:
        return [gap for gap in self.irony_gaps if not gap.protagonist_knows]

    def get_open_loops(self) -> list[OpenLoop]:
        major = [loop for loop in self.open_loops.major if loop.status == "open"]
        minor = [loop for loop in self.open_loops.minor if loop.status == "open"]
        return major + minor

