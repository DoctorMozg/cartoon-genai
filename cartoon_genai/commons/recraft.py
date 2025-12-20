from __future__ import annotations

import logging

import httpx
from pydantic import BaseModel

from cartoon_genai.settings import settings

logger = logging.getLogger(__name__)


class ImageGenerationRequest(BaseModel):
    prompt: str
    style: str = "digital_illustration"
    substyle: str | None = None
    size: str = "1080x1920"
    model: str = "recraftv3"
    style_id: str | None = None


class GeneratedImage(BaseModel):
    url: str
    image_id: str


class CreatedStyle(BaseModel):
    id: str


class RecraftClient:
    def __init__(self) -> None:
        self._base_url = settings.recraft_base_url
        self._api_key = settings.recraft_api_key
        self._timeout = 120.0

    def _get_headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

    def generate_image(self, request: ImageGenerationRequest) -> GeneratedImage:
        logger.info("Generating image with prompt: %s...", request.prompt[:50])
        logger.debug("Request params: style=%s, size=%s", request.style, request.size)

        payload: dict[str, str] = {
            "prompt": request.prompt,
            "model": request.model,
            "size": request.size,
        }

        if request.style_id:
            payload["style_id"] = request.style_id
        else:
            payload["style"] = request.style
            if request.substyle:
                payload["substyle"] = request.substyle

        with httpx.Client(timeout=self._timeout) as client:
            response = client.post(
                f"{self._base_url}/images/generations",
                headers=self._get_headers(),
                json=payload,
            )
            response.raise_for_status()
            data: dict[str, list[dict[str, str]]] = response.json()

        image_data = data["data"][0]
        logger.info("Image generated: id=%s", image_data["id"])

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

        logger.debug("Downloaded %d bytes", len(content))
        return content

    def create_style(
        self,
        image_path: str,
        style: str = "digital_illustration",
    ) -> CreatedStyle:
        logger.info("Creating custom style from image: %s", image_path)

        with open(image_path, "rb") as f:
            files = {"file": f}
            data = {"style": style}

            with httpx.Client(timeout=self._timeout) as client:
                response = client.post(
                    f"{self._base_url}/styles",
                    headers={"Authorization": f"Bearer {self._api_key}"},
                    files=files,
                    data=data,
                )
                response.raise_for_status()
                result: dict[str, str] = response.json()

        logger.info("Custom style created: id=%s", result["id"])
        return CreatedStyle(id=result["id"])


def get_recraft_client() -> RecraftClient:
    return RecraftClient()
