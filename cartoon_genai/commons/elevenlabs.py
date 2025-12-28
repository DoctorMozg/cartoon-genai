from __future__ import annotations

import base64
import logging

import httpx
from elevenlabs import VoiceSettings as ElevenLabsVoiceSettings
from elevenlabs.client import ElevenLabs
from pydantic import BaseModel

from cartoon_genai.audio.timing import SpeechTiming, characters_to_words
from cartoon_genai.settings import settings

logger = logging.getLogger(__name__)

DEFAULT_OUTPUT_FORMAT = "mp3_44100_128"

# ElevenLabs v3 only accepts: 0.0 (Creative), 0.5 (Natural), 1.0 (Robust)
STABILITY_CREATIVE = 0.0
STABILITY_NATURAL = 0.5
STABILITY_ROBUST = 1.0
VALID_V3_STABILITY = {STABILITY_CREATIVE, STABILITY_NATURAL, STABILITY_ROBUST}
STABILITY_THRESHOLD_LOW = 0.25
STABILITY_THRESHOLD_HIGH = 0.75

DEFAULT_STABILITY = STABILITY_CREATIVE
DEFAULT_STYLE = 0.8
DEFAULT_SPEED = 1.2  # 20% faster, max recommended for quality


def _normalize_stability(value: float) -> float:
    if value in VALID_V3_STABILITY:
        return value
    if value < STABILITY_THRESHOLD_LOW:
        return STABILITY_CREATIVE
    if value < STABILITY_THRESHOLD_HIGH:
        return STABILITY_NATURAL
    return STABILITY_ROBUST


class Voice(BaseModel):
    voice_id: str
    name: str
    category: str
    description: str = ""


class ElevenLabsClient:
    def __init__(
        self,
        stability: float = DEFAULT_STABILITY,
        style: float = DEFAULT_STYLE,
        speed: float = DEFAULT_SPEED,
    ) -> None:
        self._client = ElevenLabs(api_key=settings.elevenlabs_api_key)
        self._model = settings.elevenlabs_model
        self._speed = speed
        normalized_stability = _normalize_stability(stability)
        self._voice_settings = ElevenLabsVoiceSettings(
            stability=normalized_stability,
            similarity_boost=0.75,
            style=style,
            use_speaker_boost=True,
        )

    def list_voices(self) -> list[Voice]:
        logger.info("Fetching available voices")
        response = self._client.voices.get_all()

        voices = []
        for v in response.voices:
            name = v.name
            description = ""
            if " - " in name:
                name, description = name.split(" - ", 1)
            voices.append(
                Voice(
                    voice_id=v.voice_id,
                    name=name.strip(),
                    category=v.category or "unknown",
                    description=description.strip(),
                )
            )

        logger.info("Found %d voices", len(voices))
        return voices

    def design_voice(self, description: str, name: str) -> Voice:
        logger.info("Designing voice: %s", name)

        result = self._client.text_to_voice.create_previews(
            voice_description=description,
            text="The city had a way of swallowing people whole.",
        )

        preview = result.previews[0]
        voice = self._client.text_to_voice.create_voice_from_preview(
            voice_name=name,
            voice_description=description,
            generated_voice_id=preview.generated_voice_id,
        )

        logger.info("Voice created: %s", voice.voice_id)
        return Voice(
            voice_id=voice.voice_id,
            name=name,
            category="generated",
        )

    def generate_speech(
        self,
        text: str,
        voice_id: str,
        output_format: str = DEFAULT_OUTPUT_FORMAT,
    ) -> bytes:
        logger.info("Generating speech for voice: %s", voice_id)
        logger.debug("Text: %s", text[:50])

        audio_generator = self._client.text_to_speech.convert(
            text=text,
            voice_id=voice_id,
            model_id=self._model,
            output_format=output_format,
            voice_settings=self._voice_settings,
        )

        audio_bytes = b"".join(audio_generator)
        logger.info("Speech generated: %d bytes", len(audio_bytes))
        return audio_bytes

    def generate_speech_with_timing(
        self,
        text: str,
        voice_id: str,
    ) -> tuple[bytes, SpeechTiming]:
        logger.info("Generating speech with timing for voice: %s", voice_id)
        logger.debug("Text: %s", text[:50])

        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}/with-timestamps"

        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "xi-api-key": settings.elevenlabs_api_key,
        }

        payload = {
            "text": text,
            "model_id": self._model,
            "speed": self._speed,
            "voice_settings": {
                "stability": self._voice_settings.stability,
                "similarity_boost": self._voice_settings.similarity_boost,
                "style": self._voice_settings.style,
                "use_speaker_boost": self._voice_settings.use_speaker_boost,
            },
        }

        with httpx.Client(timeout=60.0) as client:
            response = client.post(url, json=payload, headers=headers)
            response.raise_for_status()
            data = response.json()

        audio_bytes = base64.b64decode(data["audio_base64"])
        alignment = data["alignment"]

        words = characters_to_words(
            characters=alignment["characters"],
            start_times=alignment["character_start_times_seconds"],
            end_times=alignment["character_end_times_seconds"],
        )

        duration = alignment["character_end_times_seconds"][-1] if words else 0.0

        timing = SpeechTiming(text=text, words=words, duration=duration)

        logger.info(
            "Speech with timing generated: %d bytes, %d words",
            len(audio_bytes),
            len(words),
        )
        return audio_bytes, timing

    def generate_sfx(
        self,
        prompt: str,
        duration_seconds: float | None = None,
    ) -> bytes:
        logger.info("Generating SFX: %s...", prompt[:50])

        audio_generator = self._client.text_to_sound_effects.convert(
            text=prompt,
            duration_seconds=duration_seconds,
        )

        audio_bytes = b"".join(audio_generator)
        logger.info("SFX generated: %d bytes", len(audio_bytes))
        return audio_bytes


def get_elevenlabs_client(
    stability: float = DEFAULT_STABILITY,
    style: float = DEFAULT_STYLE,
    speed: float = DEFAULT_SPEED,
) -> ElevenLabsClient:
    return ElevenLabsClient(stability=stability, style=style, speed=speed)
