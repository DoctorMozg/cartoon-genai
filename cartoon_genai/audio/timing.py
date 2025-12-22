from __future__ import annotations

import logging
from pathlib import Path

import yaml
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class WordTiming(BaseModel):
    word: str
    start: float
    end: float


class SpeechTiming(BaseModel):
    text: str
    words: list[WordTiming]
    duration: float


def characters_to_words(
    characters: list[str],
    start_times: list[float],
    end_times: list[float],
) -> list[WordTiming]:
    words: list[WordTiming] = []
    current_word = ""
    word_start: float | None = None

    for i, char in enumerate(characters):
        if char in (" ", "\n", "\t"):
            if current_word and word_start is not None:
                words.append(
                    WordTiming(
                        word=current_word,
                        start=word_start,
                        end=end_times[i - 1] if i > 0 else start_times[i],
                    )
                )
            current_word = ""
            word_start = None
        else:
            if word_start is None:
                word_start = start_times[i]
            current_word += char

    if current_word and word_start is not None:
        words.append(
            WordTiming(
                word=current_word,
                start=word_start,
                end=end_times[-1] if end_times else word_start,
            )
        )

    return words


def save_timing(timing: SpeechTiming, audio_path: Path) -> Path:
    timing_path = audio_path.with_suffix(".timing.yaml")
    timing_path.write_text(yaml.dump(timing.model_dump(), allow_unicode=True))
    logger.debug("Saved timing: %s", timing_path)
    return timing_path


def load_timing(audio_path: Path) -> SpeechTiming | None:
    timing_path = audio_path.with_suffix(".timing.yaml")
    if not timing_path.exists():
        return None
    data = yaml.safe_load(timing_path.read_text())
    return SpeechTiming.model_validate(data)

