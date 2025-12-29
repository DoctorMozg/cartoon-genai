from __future__ import annotations

import asyncio
import json
import logging
from functools import cache
from pathlib import Path

import httpx

from cartoon_genai.commons.constants import (
    CHARACTER_REFERENCE_STRENGTH,
    CHARACTER_REFERENCE_WEIGHT,
    KINO_CHARACTER_REFERENCE_ID,
    KINO_STYLE_REFERENCE_ID,
    LEONARDO_MODEL_ID,
    LEONARDO_MODEL_PHOENIX,
    PHOENIX_CHARACTER_REFERENCE_ID,
    PHOENIX_STYLE_REFERENCE_ID,
    STYLE_REFERENCE_STRENGTH,
    STYLE_REFERENCE_WEIGHT,
)
from cartoon_genai.settings import settings


def _get_preprocessor_ids() -> tuple[int, int]:
    if LEONARDO_MODEL_ID == LEONARDO_MODEL_PHOENIX:
        return PHOENIX_STYLE_REFERENCE_ID, PHOENIX_CHARACTER_REFERENCE_ID
    return KINO_STYLE_REFERENCE_ID, KINO_CHARACTER_REFERENCE_ID


def _build_controlnets(
    style_image_id: str | None,
    character_image_id: str | None,
) -> list[dict]:
    style_ref_id, char_ref_id = _get_preprocessor_ids()
    controlnets = []
    is_phoenix = LEONARDO_MODEL_ID == LEONARDO_MODEL_PHOENIX

    if style_image_id:
        style_controlnet: dict = {
            "initImageId": style_image_id,
            "initImageType": "UPLOADED",
            "preprocessorId": style_ref_id,
            "strengthType": STYLE_REFERENCE_STRENGTH,
        }
        if not is_phoenix and STYLE_REFERENCE_WEIGHT is not None:
            style_controlnet["weight"] = STYLE_REFERENCE_WEIGHT
        controlnets.append(style_controlnet)

    if character_image_id:
        char_controlnet: dict = {
            "initImageId": character_image_id,
            "initImageType": "UPLOADED",
            "preprocessorId": char_ref_id,
            "strengthType": CHARACTER_REFERENCE_STRENGTH,
        }
        if not is_phoenix and CHARACTER_REFERENCE_WEIGHT is not None:
            char_controlnet["weight"] = CHARACTER_REFERENCE_WEIGHT
        controlnets.append(char_controlnet)

    return controlnets


logger = logging.getLogger(__name__)

BASE_URL = "https://cloud.leonardo.ai/api/rest/v1"

POLL_INTERVAL = 2.0
POLL_TIMEOUT = 300.0

HTTP_BAD_REQUEST = 400
HTTP_FORBIDDEN = 403

MODERATION_PATTERNS_FORBIDDEN = (
    "moderated",
    "inappropriate",
    "filter indicates",
    "content policy",
    "blocked",
)

MODERATION_PATTERNS_BAD_REQUEST = (
    "stricter filtering",
    "safety",
)


def _is_moderation_error(status_code: int, error_str: str) -> bool:
    if status_code == HTTP_FORBIDDEN:
        return any(pattern in error_str for pattern in MODERATION_PATTERNS_FORBIDDEN)
    if status_code == HTTP_BAD_REQUEST:
        return any(pattern in error_str for pattern in MODERATION_PATTERNS_BAD_REQUEST)
    return False


class ContentModerationError(Exception):
    def __init__(self, reason: str, prompt: str) -> None:
        self.reason = reason
        self.prompt = prompt
        super().__init__(f"Content moderated: {reason}")


class LeonardoClient:
    def __init__(self) -> None:
        self._api_key = settings.leonardo_api_key
        self._timeout = 120.0

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

    async def upload_image(self, image_path: Path) -> str:
        logger.info("Uploading image: %s", image_path.name)

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            init_resp = await client.post(
                f"{BASE_URL}/init-image",
                headers=self._headers(),
                json={"extension": "png"},
            )
            init_resp.raise_for_status()
            init_data = init_resp.json()

            upload_url = init_data["uploadInitImage"]["url"]
            fields_str = init_data["uploadInitImage"]["fields"]
            image_id = init_data["uploadInitImage"]["id"]

            form_data: dict[str, str] = json.loads(fields_str)
            image_bytes = image_path.read_bytes()

            files = {"file": ("image.png", image_bytes, "image/png")}
            upload_resp = await client.post(upload_url, data=form_data, files=files)
            upload_resp.raise_for_status()

        logger.info("Image uploaded: %s", image_id)
        return str(image_id)

    async def generate_image(  # noqa: PLR0913
        self,
        prompt: str,
        width: int,
        height: int,
        style_image_id: str | None = None,
        character_image_id: str | None = None,
        negative_prompt: str | None = None,
        style_uuid: str | None = None,
    ) -> bytes:
        logger.info("Generating image: %s...", prompt[:50])

        controlnets = _build_controlnets(style_image_id, character_image_id)

        payload: dict = {
            "prompt": prompt,
            "modelId": LEONARDO_MODEL_ID,
            "width": width,
            "height": height,
            "num_images": 1,
            "ultra": True,
        }

        if negative_prompt:
            payload["negative_prompt"] = negative_prompt

        if style_uuid:
            payload["styleUUID"] = style_uuid

        if controlnets:
            payload["controlnets"] = controlnets

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            gen_resp = await client.post(
                f"{BASE_URL}/generations",
                headers=self._headers(),
                json=payload,
            )
            if not gen_resp.is_success:
                error_detail = {}
                try:
                    error_detail = gen_resp.json()
                    logger.error(
                        "Leonardo API error %d: %s",
                        gen_resp.status_code,
                        error_detail,
                    )
                except (ValueError, KeyError):
                    logger.error(
                        "Leonardo API error %d: %s", gen_resp.status_code, gen_resp.text
                    )

                error_str = str(error_detail).lower()
                is_moderation = _is_moderation_error(gen_resp.status_code, error_str)

                if is_moderation:
                    reason = error_detail.get("error", "Content policy violation")
                    raise ContentModerationError(reason=reason, prompt=prompt)

            gen_resp.raise_for_status()

            gen_data = gen_resp.json()
            generation_id = gen_data["sdGenerationJob"]["generationId"]
            logger.debug("Generation started: %s", generation_id)

        image_url = await self._poll_generation(generation_id)
        return await self._download_image(image_url)

    async def _poll_generation(self, generation_id: str) -> str:
        logger.debug("Polling generation: %s", generation_id)
        elapsed = 0.0

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            while elapsed < POLL_TIMEOUT:
                resp = await client.get(
                    f"{BASE_URL}/generations/{generation_id}",
                    headers=self._headers(),
                )
                resp.raise_for_status()
                data = resp.json()

                status = data["generations_by_pk"]["status"]
                if status == "COMPLETE":
                    url: str = data["generations_by_pk"]["generated_images"][0]["url"]
                    logger.info("Generation complete: %s", generation_id)
                    return url

                if status == "FAILED":
                    msg = f"Generation failed: {generation_id}"
                    raise RuntimeError(msg)

                await asyncio.sleep(POLL_INTERVAL)
                elapsed += POLL_INTERVAL

        msg = f"Generation timeout: {generation_id}"
        raise TimeoutError(msg)

    async def _download_image(self, url: str) -> bytes:
        logger.debug("Downloading image: %s", url[:50])

        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()

        content: bytes = resp.content
        logger.debug("Downloaded %d bytes", len(content))
        return content


@cache
def get_leonardo_client() -> LeonardoClient:
    return LeonardoClient()
