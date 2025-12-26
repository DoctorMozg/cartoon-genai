from __future__ import annotations

from pydantic import BaseModel, Field


class PacingIssue(BaseModel):
    scene_id: int
    issue_type: str = Field(
        description="Type: low_tension, predictable, missing_beat, weak_hook"
    )
    description: str
    suggestion: str


class CriticReport(BaseModel):
    overall_score: int = Field(ge=1, le=10, description="1-10 pacing score")
    hook_effective: bool
    cliffhanger_strong: bool
    has_pattern_interrupt: bool
    issues: list[PacingIssue] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    density_suggestions: list[str] = Field(default_factory=list)

