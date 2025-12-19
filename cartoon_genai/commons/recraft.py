from __future__ import annotations

import logging

import httpx
from pydantic import BaseModel

from cartoon_genai.settings import settings

logger = logging.getLogger(__name__)


class ImageGenerationRequest(BaseModel):
    prompt: str
    style: str = "digital_illustration"
    size: str = "1080x1920"


class GeneratedImage(BaseModel):
    url: str
    image_id: str


class RecraftClient:
    def __init__(self) -> None:
        self._base_url = settings.recraft_base_url
        self._api_key = settings.recraft_api_key

    def _get_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

    def generate_image(self, request: ImageGenerationRequest) -> GeneratedImage:
        logger.info("Generating image with prompt: %s", request.prompt[:50])

        with httpx.Client(timeout=120.0) as client:
            response = client.post(
                f"{self._base_url}/images/generations",
                headers=self._get_headers(),
                json={
                    "prompt": request.prompt,
                    "style": request.style,
                    "size": request.size,
                },
            )
            response.raise_for_status()
            data = response.json()

        image_data = data["data"][0]
        logger.info("Image generated successfully: %s", image_data["id"])

        return GeneratedImage(
            url=image_data["url"],
            image_id=image_data["id"],
        )

    def download_image(self, url: str) -> bytes:
        logger.debug("Downloading image from: %s", url)

        with httpx.Client(timeout=60.0) as client:
            response = client.get(url)
            response.raise_for_status()
            content: bytes = response.content

        return content


def get_recraft_client() -> RecraftClient:
    return RecraftClient()
