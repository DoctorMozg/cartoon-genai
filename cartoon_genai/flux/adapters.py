from __future__ import annotations

import logging
from pathlib import Path

import torch
from diffusers.utils import load_image
from huggingface_hub import hf_hub_download
from PIL import Image

from cartoon_genai.flux.constants import (
    IP_ADAPTER_IMAGE_ENCODER,
    IP_ADAPTER_NUM_TOKENS,
    IP_ADAPTER_REPO,
    IP_ADAPTER_WEIGHT,
)
from cartoon_genai.flux.infer_flux_ipa_siglip import IPAdapter

logger = logging.getLogger(__name__)

_ip_adapter: IPAdapter | None = None


def get_ip_adapter_path() -> str:
    """Download IP-Adapter weights and return local path."""
    logger.info("Downloading IP-Adapter weights...")
    path: str = hf_hub_download(repo_id=IP_ADAPTER_REPO, filename=IP_ADAPTER_WEIGHT)
    return path


def create_ip_adapter(pipe: object) -> IPAdapter:
    """Create IP-Adapter wrapper for the given pipeline."""
    global _ip_adapter  # noqa: PLW0603
    if _ip_adapter is not None:
        return _ip_adapter

    logger.info("Initializing IP-Adapter...")
    ip_ckpt = get_ip_adapter_path()

    _ip_adapter = IPAdapter(  # type: ignore[no-untyped-call]
        sd_pipe=pipe,
        image_encoder_path=IP_ADAPTER_IMAGE_ENCODER,
        ip_ckpt=ip_ckpt,
        device="cuda",
        num_tokens=IP_ADAPTER_NUM_TOKENS,
    )
    logger.info("IP-Adapter ready")
    return _ip_adapter


def load_reference_image(image_path: Path) -> Image.Image:
    """Load an image for use as reference."""
    return load_image(str(image_path))
