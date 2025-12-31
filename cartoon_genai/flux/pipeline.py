from __future__ import annotations

import gc
import logging

import torch
from transformers import BitsAndBytesConfig, T5EncoderModel

from cartoon_genai.flux.constants import BASE_MODEL_ID
from cartoon_genai.flux.pipeline_flux_ipa import FluxPipeline
from cartoon_genai.flux.transformer_flux import FluxTransformer2DModel
from cartoon_genai.settings import settings

logger = logging.getLogger(__name__)

_pipeline: FluxPipeline | None = None


def _clear_cuda_cache() -> None:
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.synchronize()


def _get_quantization_config() -> BitsAndBytesConfig:
    return BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=False,
    )


def get_pipeline() -> FluxPipeline:
    global _pipeline  # noqa: PLW0603
    if _pipeline is not None:
        return _pipeline

    logger.info("Loading Flux.1 [dev] with NF4 + IP-Adapter support...")
    quant_config = _get_quantization_config()

    # Load custom transformer with NF4 quantization
    logger.info("Loading custom transformer with NF4...")
    transformer = FluxTransformer2DModel.from_pretrained(
        BASE_MODEL_ID,
        subfolder="transformer",
        quantization_config=quant_config,
        torch_dtype=torch.bfloat16,
        token=settings.hf_token,
    )

    # Load T5-XXL text encoder
    logger.info("Loading T5-XXL text encoder...")
    text_encoder_2 = T5EncoderModel.from_pretrained(
        BASE_MODEL_ID,
        subfolder="text_encoder_2",
        torch_dtype=torch.bfloat16,
        token=settings.hf_token,
    )

    # Assemble pipeline with custom components
    logger.info("Assembling pipeline...")
    _pipeline = FluxPipeline.from_pretrained(
        BASE_MODEL_ID,
        transformer=transformer,
        text_encoder_2=text_encoder_2,
        torch_dtype=torch.bfloat16,
        token=settings.hf_token,
    )
    _pipeline.enable_model_cpu_offload()
    logger.info("Flux pipeline ready with NF4 + IP-Adapter support")
    return _pipeline


def unload_pipeline() -> None:
    global _pipeline  # noqa: PLW0603
    if _pipeline is not None:
        del _pipeline
        _pipeline = None
        _clear_cuda_cache()
        logger.info("Flux pipeline unloaded")
