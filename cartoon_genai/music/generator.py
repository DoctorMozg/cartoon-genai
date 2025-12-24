from __future__ import annotations

import io
import logging
from typing import TYPE_CHECKING

import torch
from pydub import AudioSegment

from cartoon_genai.music.constants import (
    CROSSFADE_MS,
    FADE_IN_MS,
    FADE_OUT_MS,
    MAX_GENERATION_SECONDS,
    MODEL_ID,
    SAMPLE_RATE,
)

if TYPE_CHECKING:
    from transformers import MusicgenForConditionalGeneration, MusicgenProcessor

logger = logging.getLogger(__name__)

_model: MusicgenForConditionalGeneration | None = None
_processor: MusicgenProcessor | None = None


def load_model(model_id: str = MODEL_ID) -> tuple[MusicgenForConditionalGeneration, MusicgenProcessor]:
    global _model, _processor
    if _model is not None and _processor is not None:
        return _model, _processor

    logger.info("Loading MusicGen model: %s", model_id)
    from transformers import MusicgenForConditionalGeneration, MusicgenProcessor

    _processor = MusicgenProcessor.from_pretrained(model_id)
    _model = MusicgenForConditionalGeneration.from_pretrained(model_id)

    if torch.cuda.is_available():
        _model = _model.to("cuda")
        logger.info("MusicGen model loaded on CUDA")
    else:
        logger.info("MusicGen model loaded on CPU")

    return _model, _processor


def unload_model() -> None:
    global _model, _processor
    if _model is not None:
        logger.info("Unloading MusicGen model")
        del _model
        del _processor
        _model = None
        _processor = None
        torch.cuda.empty_cache()


def generate_chunk(
    model: MusicgenForConditionalGeneration,
    processor: MusicgenProcessor,
    prompt: str,
) -> AudioSegment:
    logger.debug("Generating %ds music chunk", MAX_GENERATION_SECONDS)

    inputs = processor(text=[prompt], padding=True, return_tensors="pt")

    if torch.cuda.is_available():
        inputs = inputs.to("cuda")

    max_tokens = int(MAX_GENERATION_SECONDS * 50)

    with torch.inference_mode():
        audio_values = model.generate(**inputs, max_new_tokens=max_tokens)

    audio_array = audio_values[0, 0].cpu().numpy()

    audio_segment = AudioSegment(
        audio_array.tobytes(),
        frame_rate=SAMPLE_RATE,
        sample_width=4,
        channels=1,
    )

    buffer = io.BytesIO()
    audio_segment.export(buffer, format="wav")
    buffer.seek(0)

    return AudioSegment.from_wav(buffer)


def extend_with_loop(
    audio: AudioSegment,
    target_duration_ms: int,
) -> AudioSegment:
    if len(audio) >= target_duration_ms:
        result = audio[:target_duration_ms]
        return result.fade_in(FADE_IN_MS).fade_out(FADE_OUT_MS)

    effective_chunk_ms = len(audio) - CROSSFADE_MS
    if effective_chunk_ms <= 0:
        effective_chunk_ms = len(audio) // 2

    loops_needed = (target_duration_ms - len(audio)) // effective_chunk_ms + 1
    logger.debug("Looping audio %d times to reach %d ms", loops_needed, target_duration_ms)

    result = audio
    for i in range(loops_needed):
        result = result.append(audio, crossfade=CROSSFADE_MS)
        if len(result) >= target_duration_ms:
            logger.debug("Reached target duration after %d loops", i + 1)
            break

    result = result[:target_duration_ms]
    return result.fade_in(FADE_IN_MS).fade_out(FADE_OUT_MS)


def generate_music(
    prompt: str,
    duration_seconds: float,
    model_id: str = MODEL_ID,
) -> AudioSegment:
    logger.info("Generating music: %.1fs, prompt: %s", duration_seconds, prompt[:50])

    model, processor = load_model(model_id)
    chunk = generate_chunk(model, processor, prompt)

    target_ms = int(duration_seconds * 1000)
    result = extend_with_loop(chunk, target_ms)

    logger.info("Generated music: %d ms", len(result))
    return result
