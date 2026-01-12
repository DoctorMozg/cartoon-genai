from __future__ import annotations

import warnings

from diffusers.utils import logging as diffusers_logging

diffusers_logging.set_verbosity_error()
warnings.filterwarnings(
    "ignore",
    message="cross_attention_kwargs.*image_emb.*not expected by FluxAttnProcessor",
)

from cartoon_genai.flux.service import (  # noqa: E402
    FluxClient,
    ImageParams,
    clear_flux_cache,
    get_flux_client,
    unload_flux_models,
)

__all__ = [
    "FluxClient",
    "ImageParams",
    "clear_flux_cache",
    "get_flux_client",
    "unload_flux_models",
]
