from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path

import yaml
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

HISTORY_DIR = Path("./history/bubbles")


class BubbleAttemptRecord(BaseModel):
    attempt: int
    prompt_used: str
    overall_pass: bool
    text_matches: bool
    detected_text: str
    issues: list[str] = Field(default_factory=list)
    prompt_suggestion: str | None = None
    candidate_file: str


class BubbleHistoryRecord(BaseModel):
    timestamp: str
    effect_id: str
    expected_text: str
    style: str
    attempts: list[BubbleAttemptRecord] = Field(default_factory=list)
    final_pass: bool
    final_attempt: int
    total_attempts: int


class BubbleHistoryCollector:
    def __init__(self, effect_id: str, expected_text: str, style: str) -> None:
        self._effect_id = effect_id
        self._expected_text = expected_text
        self._style = style
        self._attempts: list[BubbleAttemptRecord] = []
        self._timestamp = datetime.now(UTC).isoformat()

    def add_attempt(  # noqa: PLR0913
        self,
        attempt: int,
        prompt_used: str,
        overall_pass: bool,
        text_matches: bool,
        detected_text: str,
        issues: list[str],
        prompt_suggestion: str | None,
        candidate_file: str,
    ) -> None:
        record = BubbleAttemptRecord(
            attempt=attempt,
            prompt_used=prompt_used,
            overall_pass=overall_pass,
            text_matches=text_matches,
            detected_text=detected_text,
            issues=issues,
            prompt_suggestion=prompt_suggestion,
            candidate_file=candidate_file,
        )
        self._attempts.append(record)

    def finalize(self, final_pass: bool, final_attempt: int) -> None:
        record = BubbleHistoryRecord(
            timestamp=self._timestamp,
            effect_id=self._effect_id,
            expected_text=self._expected_text,
            style=self._style,
            attempts=self._attempts,
            final_pass=final_pass,
            final_attempt=final_attempt,
            total_attempts=len(self._attempts),
        )
        self._save_history(record)

    def _save_history(self, record: BubbleHistoryRecord) -> None:
        HISTORY_DIR.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_{self._effect_id}.yaml"
        filepath = HISTORY_DIR / filename

        data = record.model_dump(mode="json")
        filepath.write_text(yaml.dump(data, allow_unicode=True, sort_keys=False))

        logger.info("Bubble validation history saved: %s", filepath)
