from __future__ import annotations

import gc
import io
import logging
import random
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import torch
from PIL import Image

from cartoon_genai.flux.adapters import create_ip_adapter, load_reference_image
from cartoon_genai.flux.constants import (
    GUIDANCE_SCALE,
    IP_ADAPTER_CHARACTER_SCALE,
    IP_ADAPTER_STYLE_SCALE,
    NUM_INFERENCE_STEPS,
)
from cartoon_genai.flux.infer_flux_ipa_siglip import IPAdapter, resize_img
from cartoon_genai.flux.pipeline import get_pipeline, unload_pipeline

logger = logging.getLogger(__name__)

_image_cache: dict[str, Image.Image] = {}


def clear_flux_cache() -> None:
    """Clear CUDA memory after Flux image generation."""
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.synchronize()


def unload_flux_models() -> None:
    if get_flux_client.cache_info().currsize > 0:
        client = get_flux_client()
        client.unload()

    get_flux_client.cache_clear()
    unload_pipeline()
    _image_cache.clear()
    clear_flux_cache()
    logger.info("Flux models fully unloaded")


@dataclass
class ImageParams:
    prompt: str
    width: int
    height: int
    style_image_id: str | None = None
    style_scale: float = IP_ADAPTER_STYLE_SCALE
    character_image_id: str | None = None
    character_scale: float = IP_ADAPTER_CHARACTER_SCALE


class FluxClient:
    def __init__(self) -> None:
        self._ip_adapter: IPAdapter | None = None

    def unload(self) -> None:
        if self._ip_adapter is not None:
            del self._ip_adapter.image_encoder
            del self._ip_adapter.image_proj_model
            del self._ip_adapter
            self._ip_adapter = None
            logger.debug("IP adapter unloaded")

    def _ensure_ip_adapter(self) -> IPAdapter:
        if self._ip_adapter is None:
            pipe = get_pipeline()
            self._ip_adapter = create_ip_adapter(pipe)
        return self._ip_adapter

    def upload_image(self, image_path: Path) -> str:
        key = str(image_path)
        if key not in _image_cache:
            logger.debug("Caching image: %s", image_path.name)
            img = load_reference_image(image_path)
            _image_cache[key] = resize_img(img)  # type: ignore[no-untyped-call]
        return key

    def _get_combined_embeddings(
        self,
        ip_adapter: IPAdapter,
        style_image: Image.Image | None,
        character_image: Image.Image | None,
        style_scale: float = IP_ADAPTER_STYLE_SCALE,
        character_scale: float = IP_ADAPTER_CHARACTER_SCALE,
    ) -> torch.Tensor:
        embeddings = []
        weights = []

        if style_image is not None:
            style_emb = ip_adapter.get_image_embeds(pil_image=style_image)
            embeddings.append(style_emb)
            weights.append(style_scale)
            logger.debug("Added style embedding with scale %.2f", style_scale)

        if character_image is not None:
            char_emb = ip_adapter.get_image_embeds(pil_image=character_image)
            embeddings.append(char_emb)
            weights.append(character_scale)
            logger.debug("Added character embedding with scale %.2f", character_scale)

        if not embeddings:
            msg = "At least one reference image required"
            raise ValueError(msg)

        # Weighted combination of embeddings
        total_weight = sum(weights)
        combined = sum(
            emb * (w / total_weight) for emb, w in zip(embeddings, weights, strict=True)
        )

        # Use the stronger of the two scales for the overall IP-Adapter influence
        effective_scale = max(weights)
        ip_adapter.set_scale(effective_scale)  # type: ignore[no-untyped-call]
        logger.debug("Effective IP-Adapter scale: %.2f", effective_scale)

        return combined  # type: ignore[return-value]

    async def generate_image(self, params: ImageParams) -> bytes:
        logger.info("Generating image: %s...", params.prompt[:50])

        style_image = (
            _image_cache.get(params.style_image_id) if params.style_image_id else None
        )
        character_image = (
            _image_cache.get(params.character_image_id)
            if params.character_image_id
            else None
        )

        if style_image is not None or character_image is not None:
            ip_adapter = self._ensure_ip_adapter()
            combined_emb = self._get_combined_embeddings(
                ip_adapter,
                style_image,
                character_image,
                params.style_scale,
                params.character_scale,
            )

            seed = random.randint(0, 2**32 - 1)
            logger.debug("Using seed: %d", seed)
            generator = torch.Generator(ip_adapter.device).manual_seed(seed)
            images = ip_adapter.pipe(
                prompt=params.prompt,
                image_emb=combined_emb,
                guidance_scale=GUIDANCE_SCALE,
                num_inference_steps=NUM_INFERENCE_STEPS,
                generator=generator,
                width=params.width,
                height=params.height,
            ).images
            image = images[0]
        else:
            pipe = get_pipeline()
            seed = random.randint(0, 2**32 - 1)
            logger.debug("Using seed: %d", seed)
            with torch.inference_mode():
                image = pipe(
                    prompt=params.prompt,
                    width=params.width,
                    height=params.height,
                    num_inference_steps=NUM_INFERENCE_STEPS,
                    guidance_scale=GUIDANCE_SCALE,
                    generator=torch.Generator(device="cuda").manual_seed(seed),
                ).images[0]

        buffer = io.BytesIO()
        image.save(buffer, format="PNG")
        image_bytes = buffer.getvalue()

        logger.info("Image generated: %d bytes", len(image_bytes))
        return image_bytes


@cache
def get_flux_client() -> FluxClient:
    return FluxClient()
