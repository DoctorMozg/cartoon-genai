from __future__ import annotations

import io
import logging

import numpy as np
import torch
from pydub import AudioSegment
from scipy.io import wavfile
from transformers import MusicgenForConditionalGeneration, MusicgenProcessor

from cartoon_genai.music.constants import (
    CROSSFADE_MS,
    FADE_IN_MS,
    FADE_OUT_MS,
    MAX_GENERATION_SECONDS,
    MODEL_ID,
    SAMPLE_RATE,
)

logger = logging.getLogger(__name__)


class MusicGenerator:
    _instance: MusicGenerator | None = None

    def __init__(self) -> None:
        self.model: MusicgenForConditionalGeneration | None = None
        self.processor: MusicgenProcessor | None = None
        self.model_id: str | None = None

    @classmethod
    def get_instance(cls) -> MusicGenerator:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def load(self, model_id: str = MODEL_ID) -> None:
        if self.model is not None and self.model_id == model_id:
            return

        logger.info("Loading MusicGen model: %s", model_id)
        self.processor = MusicgenProcessor.from_pretrained(model_id)
        self.model = MusicgenForConditionalGeneration.from_pretrained(model_id)
        self.model_id = model_id

        if torch.cuda.is_available():
            self.model = self.model.to("cuda")
            logger.info("MusicGen model loaded on CUDA")
        else:
            logger.info("MusicGen model loaded on CPU")

    def unload(self) -> None:
        if self.model is not None:
            logger.info("Unloading MusicGen model")
            del self.model
            del self.processor
            self.model = None
            self.processor = None
            self.model_id = None
            torch.cuda.empty_cache()

    def generate_chunk(self, prompt: str) -> AudioSegment:
        if self.model is None or self.processor is None:
            msg = "Model not loaded. Call load() first."
            raise RuntimeError(msg)

        logger.debug("Generating %ds music chunk", MAX_GENERATION_SECONDS)

        inputs = self.processor(text=[prompt], padding=True, return_tensors="pt")

        if torch.cuda.is_available():
            inputs = inputs.to("cuda")

        max_tokens = int(MAX_GENERATION_SECONDS * 50)

        with torch.inference_mode():
            audio_values = self.model.generate(**inputs, max_new_tokens=max_tokens)

        audio_array = audio_values[0, 0].cpu().numpy()
        audio_array = np.clip(audio_array, -1.0, 1.0)
        audio_int16 = (audio_array * 32767).astype(np.int16)

        buffer = io.BytesIO()
        wavfile.write(buffer, SAMPLE_RATE, audio_int16)
        buffer.seek(0)

        return AudioSegment.from_wav(buffer)


def extend_with_loop(audio: AudioSegment, target_duration_ms: int) -> AudioSegment:
    if len(audio) >= target_duration_ms:
        result = audio[:target_duration_ms]
        return result.fade_in(FADE_IN_MS).fade_out(FADE_OUT_MS)

    effective_chunk_ms = len(audio) - CROSSFADE_MS
    if effective_chunk_ms <= 0:
        effective_chunk_ms = len(audio) // 2

    loops_needed = (target_duration_ms - len(audio)) // effective_chunk_ms + 1
    logger.debug(
        "Looping audio %d times to reach %d ms", loops_needed, target_duration_ms
    )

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

    generator = MusicGenerator.get_instance()
    generator.load(model_id)

    chunk = generator.generate_chunk(prompt)
    chunk = chunk.normalize()

    target_ms = int(duration_seconds * 1000)
    result = extend_with_loop(chunk, target_ms)
    result = result.normalize()

    logger.info("Generated music: %d ms", len(result))
    return result


def unload_model() -> None:
    MusicGenerator.get_instance().unload()
