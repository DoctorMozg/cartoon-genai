from __future__ import annotations

import gc
import logging
import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import torch
from diffusers import WanImageToVideoPipeline

os.environ.setdefault("PYTORCH_ALLOC_CONF", "expandable_segments:True")
from diffusers.utils import export_to_video, load_image
from huggingface_hub import try_to_load_from_cache
from PIL import Image
from rife_ncnn_vulkan_python import Rife
from sdnq import SDNQConfig  # noqa: F401 - registers SDNQ with diffusers
from super_image import EdsrModel, ImageLoader

from cartoon_genai.diffusion.constants import (
    FIXED_FRAMES,
    FIXED_INTERPOLATION_FACTOR,
    GRAIN_BLEND,
    GRAIN_INTENSITY,
    GUIDANCE_SCALE,
    HEIGHT,
    MODEL_ID,
    NUM_INFERENCE_STEPS,
    OUTPUT_FPS,
    OUTPUT_HEIGHT,
    OUTPUT_QUALITY,
    OUTPUT_WIDTH,
    RIFE_MODEL,
    UPSCALE_FACTOR,
    UPSCALE_MODEL,
    VIGNETTE_RADIUS,
    VIGNETTE_STRENGTH,
    WIDTH,
)

logger = logging.getLogger(__name__)


@dataclass
class VideoParams:
    image_path: Path
    prompt: str
    output_path: Path
    seed: int = 42
    inference_steps: int = NUM_INFERENCE_STEPS
    draft_mode: bool = False
    negative_prompt: str | None = None


_pipeline: WanImageToVideoPipeline | None = None
_rife: Rife | None = None
_upscaler: Any | None = None


def _clear_cuda_cache() -> None:
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.synchronize()


def clear_diffusion_cache() -> None:
    """Clear CUDA memory after diffusion operations."""
    _clear_cuda_cache()
    logger.debug("Cleared CUDA cache")


def unload_diffusion_models() -> None:
    global _pipeline, _rife, _upscaler  # noqa: PLW0603

    if _pipeline is not None:
        _pipeline.maybe_free_model_hooks()
        del _pipeline.transformer
        del _pipeline.vae
        del _pipeline.text_encoder
        del _pipeline
        _pipeline = None
        logger.info("Unloaded diffusion pipeline")

    if _rife is not None:
        del _rife
        _rife = None
        logger.info("Unloaded RIFE interpolator")

    if _upscaler is not None:
        _upscaler.to("cpu")
        del _upscaler
        _upscaler = None
        logger.info("Unloaded EDSR upscaler")

    _clear_cuda_cache()
    logger.info("Diffusion models fully unloaded")


def _is_model_cached() -> bool:
    result = try_to_load_from_cache(MODEL_ID, "model_index.json")
    return result is not None and not isinstance(result, str)


def _get_pipeline() -> WanImageToVideoPipeline:
    global _pipeline  # noqa: PLW0603
    if _pipeline is None:
        if not _is_model_cached():
            logger.info("Downloading Wan2.2-I2V-SDNQ (4-bit)... One-time download.")
        else:
            logger.info("Loading Wan2.2-I2V-SDNQ (4-bit) from cache...")

        _pipeline = WanImageToVideoPipeline.from_pretrained(
            MODEL_ID,
            torch_dtype=torch.bfloat16,
        )
        _pipeline.enable_model_cpu_offload()
        logger.info("Wan2.2-I2V-SDNQ (4-bit) model ready")
    return _pipeline


def _get_rife() -> Rife:
    global _rife  # noqa: PLW0603
    if _rife is None:
        logger.info("Initializing RIFE interpolator...")
        _rife = Rife(gpuid=0, model=RIFE_MODEL)
        logger.info("RIFE ready")
    return _rife


def _get_upscaler() -> Any:  # noqa: ANN401
    global _upscaler  # noqa: PLW0603
    if _upscaler is None:
        logger.info("Loading EDSR upscaler model...")
        _upscaler = EdsrModel.from_pretrained(UPSCALE_MODEL, scale=UPSCALE_FACTOR)
        logger.info("EDSR upscaler ready")
    return _upscaler


def _tensor_to_pil(tensor: torch.Tensor) -> Image.Image:
    tensor = tensor.squeeze(0).clamp(0, 1)
    tensor = (tensor.permute(1, 2, 0) * 255).cpu().numpy().astype("uint8")
    return Image.fromarray(tensor)


def _fit_to_target(image: Image.Image, target_w: int, target_h: int) -> Image.Image:
    src_w, src_h = image.size
    src_ratio = src_w / src_h
    target_ratio = target_w / target_h

    if src_ratio > target_ratio:
        new_h = target_h
        new_w = int(target_h * src_ratio)
    else:
        new_w = target_w
        new_h = int(target_w / src_ratio)

    resized = image.resize((new_w, new_h), Image.LANCZOS)

    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return resized.crop((left, top, left + target_w, top + target_h))


def _upscale_frame(frame: Image.Image) -> Image.Image:
    upscaler = _get_upscaler()
    inputs = ImageLoader.load_image(frame)
    with torch.no_grad():
        preds = upscaler(inputs)
    return _tensor_to_pil(preds)


def _add_grain(frame: Image.Image, seed: int) -> Image.Image:
    rng = np.random.default_rng(seed)
    arr = np.array(frame, dtype=np.float32)
    noise = rng.normal(0, GRAIN_INTENSITY, arr.shape).astype(np.float32)
    grained = arr + noise * GRAIN_BLEND
    grained = np.clip(grained, 0, 255).astype(np.uint8)
    return Image.fromarray(grained)


def _add_vignette(frame: Image.Image) -> Image.Image:
    arr = np.array(frame, dtype=np.float32)
    h, w = arr.shape[:2]

    y, x = np.ogrid[:h, :w]
    cy, cx = h / 2, w / 2
    dist = np.sqrt(((x - cx) / cx) ** 2 + ((y - cy) / cy) ** 2)

    vignette = 1 - VIGNETTE_STRENGTH * np.clip(dist / VIGNETTE_RADIUS, 0, 1) ** 2
    vignette = vignette[:, :, np.newaxis]

    result = arr * vignette
    result = np.clip(result, 0, 255).astype(np.uint8)
    return Image.fromarray(result)


def _upscale_frames(frames: list[Image.Image]) -> list[Image.Image]:
    logger.info(
        "Upscaling %d frames to %dx%d", len(frames), OUTPUT_WIDTH, OUTPUT_HEIGHT
    )
    upscaled = []
    for i, frame in enumerate(frames):
        up_frame = _upscale_frame(frame)
        up_frame = up_frame.resize((OUTPUT_WIDTH, OUTPUT_HEIGHT), Image.LANCZOS)
        up_frame = _add_grain(up_frame, seed=i)
        up_frame = _add_vignette(up_frame)
        upscaled.append(up_frame)
        if (i + 1) % 20 == 0:
            logger.debug("Upscaled %d/%d frames", i + 1, len(frames))
    logger.debug("Upscaling complete with grain and vignette")
    return upscaled


def _interpolate_frames(frames: list[Image.Image], factor: int) -> list[Image.Image]:
    if factor <= 1:
        return [_ensure_pil(f) for f in frames]

    num_passes = max(1, math.ceil(math.log2(factor)))
    logger.info(
        "RIFE interpolating %d frames with factor %d (%d passes)",
        len(frames),
        factor,
        num_passes,
    )
    rife = _get_rife()
    result = list(frames)

    for _ in range(num_passes):
        new_result = []
        for i in range(len(result) - 1):
            new_result.append(_ensure_pil(result[i]))
            interp = rife.process(_ensure_pil(result[i]), _ensure_pil(result[i + 1]))
            new_result.append(_ensure_pil(interp))
        new_result.append(_ensure_pil(result[-1]))
        result = new_result

    logger.debug("Interpolated to %d frames", len(result))
    return result


def _ensure_pil(frame: Image.Image | np.ndarray) -> Image.Image:
    if isinstance(frame, np.ndarray):
        if frame.dtype == np.float32:
            frame = (frame * 255).astype(np.uint8)
        return Image.fromarray(frame)
    return frame


def _create_static_video(
    image_path: Path,
    output_path: Path,
) -> Path:
    logger.info("Creating static video (draft mode): %s", image_path.name)

    image = load_image(str(image_path))
    image = image.resize((OUTPUT_WIDTH, OUTPUT_HEIGHT), Image.LANCZOS)

    base_duration = FIXED_FRAMES / OUTPUT_FPS
    final_duration = base_duration * FIXED_INTERPOLATION_FACTOR
    num_frames = int(final_duration * OUTPUT_FPS)

    logger.info(
        "Creating %d static frames (%.1fs at %dfps)",
        num_frames,
        final_duration,
        OUTPUT_FPS,
    )

    frames = [image] * num_frames
    export_to_video(frames, str(output_path), fps=OUTPUT_FPS)

    logger.info("Draft video complete: %s (%.1fs)", output_path, final_duration)
    return output_path


def generate_video(params: VideoParams) -> Path:
    if params.draft_mode:
        return _create_static_video(params.image_path, params.output_path)

    logger.info("Generating video for: %s", params.image_path.name)
    logger.debug("Motion prompt: %s", params.prompt)
    if params.negative_prompt:
        logger.debug("Negative prompt: %s", params.negative_prompt)

    pipe = _get_pipeline()
    image = load_image(str(params.image_path))

    image = _fit_to_target(image, WIDTH, HEIGHT)
    logger.debug("Fitted input image to %dx%d", WIDTH, HEIGHT)

    logger.info(
        "Generating %d frames → %dx RIFE (%d inference steps)",
        FIXED_FRAMES,
        FIXED_INTERPOLATION_FACTOR,
        params.inference_steps,
    )

    generator = torch.Generator(device="cuda").manual_seed(params.seed)

    raw_frames = pipe(
        image=image,
        prompt=params.prompt,
        negative_prompt=params.negative_prompt,
        height=HEIGHT,
        width=WIDTH,
        num_frames=FIXED_FRAMES,
        num_inference_steps=params.inference_steps,
        guidance_scale=GUIDANCE_SCALE,
        generator=generator,
    ).frames[0]

    _clear_cuda_cache()

    raw_duration = len(raw_frames) / OUTPUT_FPS
    logger.debug("Raw video: %d frames (%.1fs)", len(raw_frames), raw_duration)

    interp_frames = _interpolate_frames(raw_frames, FIXED_INTERPOLATION_FACTOR)
    interp_duration = len(interp_frames) / OUTPUT_FPS
    logger.debug(
        "RIFE %dx: %d frames (%.1fs)",
        FIXED_INTERPOLATION_FACTOR,
        len(interp_frames),
        interp_duration,
    )

    upscaled_frames = _upscale_frames(interp_frames)
    logger.debug("Upscaled to %dx%d", OUTPUT_WIDTH, OUTPUT_HEIGHT)

    _clear_cuda_cache()

    export_to_video(
        upscaled_frames,
        str(params.output_path),
        fps=OUTPUT_FPS,
        quality=OUTPUT_QUALITY,
        bitrate="10M",
    )

    logger.info(
        "Final video: %s (%.1fs at %dfps)",
        params.output_path,
        interp_duration,
        OUTPUT_FPS,
    )

    return params.output_path
