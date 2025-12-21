from __future__ import annotations

import base64
import logging
from dataclasses import dataclass
from pathlib import Path

import httpx
from runwayml import RunwayML

from cartoon_genai.settings import settings

logger = logging.getLogger(__name__)

_client_holder: dict[str, RunwayML] = {}


def get_runway_client() -> RunwayML:
    if "client" not in _client_holder:
        _client_holder["client"] = RunwayML(api_key=settings.runway_api_key)
        logger.info("Runway client initialized")
    return _client_holder["client"]


@dataclass
class VideoGenerationRequest:
    image_path: Path
    prompt: str
    duration: int = 5
    ratio: str = "9:16"


def image_to_base64_uri(image_path: Path) -> str:
    image_bytes = image_path.read_bytes()
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    return f"data:image/png;base64,{b64}"


def download_video(url: str) -> bytes:
    logger.info("Downloading video from: %s", url[:50])
    response = httpx.get(url, timeout=120)
    response.raise_for_status()
    content: bytes = response.content
    logger.debug("Downloaded %d bytes", len(content))
    return content
