from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path

import yaml
from pydantic import BaseModel, Field

from cartoon_genai.agents.schemas.critic import CriticReport, PacingIssue

logger = logging.getLogger(__name__)

HISTORY_DIR = Path("./history/critics")


class CriticHistoryRecord(BaseModel):
    timestamp: str
    script_title: str
    mode: str
    overall_score: int
    hook_effective: bool
    cliffhanger_strong: bool
    has_pattern_interrupt: bool
    issues: list[PacingIssue] = Field(default_factory=list)
    strengths: list[str] = Field(default_factory=list)
    density_suggestions: list[str] = Field(default_factory=list)


def save_critic_history(
    report: CriticReport,
    script_title: str,
    mode: str,
) -> None:
    HISTORY_DIR.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now(UTC)
    record = CriticHistoryRecord(
        timestamp=timestamp.isoformat(),
        script_title=script_title,
        mode=mode,
        overall_score=report.overall_score,
        hook_effective=report.hook_effective,
        cliffhanger_strong=report.cliffhanger_strong,
        has_pattern_interrupt=report.has_pattern_interrupt,
        issues=report.issues,
        strengths=report.strengths,
        density_suggestions=report.density_suggestions,
    )

    safe_name = script_title.replace(" ", "_").replace("/", "_").lower()
    timestamp_str = timestamp.strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp_str}_{safe_name}.yaml"
    filepath = HISTORY_DIR / filename

    data = record.model_dump(mode="json")
    filepath.write_text(yaml.dump(data, allow_unicode=True, sort_keys=False))

    logger.info("Critic history saved: %s", filepath)

