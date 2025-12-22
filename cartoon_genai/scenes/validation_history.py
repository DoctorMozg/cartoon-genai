from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path

import yaml
from pydantic import BaseModel, Field

from cartoon_genai.agents.scene_validator_agent import MatchScore

logger = logging.getLogger(__name__)

HISTORY_DIR = Path("./history/validations")


class ValidationAttemptRecord(BaseModel):
    attempt: int
    prompt_used: str
    score: MatchScore
    issues: list[str] = Field(default_factory=list)
    prompt_suggestion: str | None = None
    candidate_file: str


class ValidationHistoryRecord(BaseModel):
    timestamp: str
    target_file: str
    original_prompt: str
    attempts: list[ValidationAttemptRecord] = Field(default_factory=list)
    final_score: MatchScore
    final_attempt: int
    outcome: str  # "accepted", "best_selection"
    total_attempts: int


class ValidationHistoryCollector:
    def __init__(self, target_file: str, original_prompt: str) -> None:
        self._target_file = target_file
        self._original_prompt = original_prompt
        self._attempts: list[ValidationAttemptRecord] = []
        self._timestamp = datetime.now(UTC).isoformat()

    def add_attempt(  # noqa: PLR0913
        self,
        attempt: int,
        prompt_used: str,
        score: MatchScore,
        issues: list[str],
        prompt_suggestion: str | None,
        candidate_file: str,
    ) -> None:
        record = ValidationAttemptRecord(
            attempt=attempt,
            prompt_used=prompt_used,
            score=score,
            issues=issues,
            prompt_suggestion=prompt_suggestion,
            candidate_file=candidate_file,
        )
        self._attempts.append(record)

    def finalize(
        self,
        final_score: MatchScore,
        final_attempt: int,
        accepted: bool,
    ) -> None:
        outcome = "accepted" if accepted else "best_selection"

        record = ValidationHistoryRecord(
            timestamp=self._timestamp,
            target_file=self._target_file,
            original_prompt=self._original_prompt,
            attempts=self._attempts,
            final_score=final_score,
            final_attempt=final_attempt,
            outcome=outcome,
            total_attempts=len(self._attempts),
        )

        self._save_history(record)

    def _save_history(self, record: ValidationHistoryRecord) -> None:
        HISTORY_DIR.mkdir(parents=True, exist_ok=True)

        safe_name = self._target_file.replace("/", "_").replace(".", "_")
        timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{safe_name}.yaml"
        filepath = HISTORY_DIR / filename

        data = record.model_dump(mode="json")
        filepath.write_text(yaml.dump(data, allow_unicode=True, sort_keys=False))

        logger.info("Validation history saved: %s", filepath)
