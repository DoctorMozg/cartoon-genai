from __future__ import annotations

import gc
import logging
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import torch
from diffusers import WanImageToVideoPipeline

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")
from diffusers.utils import export_to_video, load_image
from huggingface_hub import try_to_load_from_cache
from PIL import Image
from rife_ncnn_vulkan_python import Rife
from sdnq import SDNQConfig  # noqa: F401 - registers SDNQ with diffusers
from super_image import EdsrModel, ImageLoader

from cartoon_genai.diffusion.constants import (
    GRAIN_BLEND,
    GRAIN_INTENSITY,
    GUIDANCE_SCALE,
    HEIGHT,
    MAX_FRAMES,
    MAX_INTERPOLATION_FACTOR,
    MIN_FRAMES,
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

_pipeline: WanImageToVideoPipeline | None = None
_rife: Rife | None = None
_upscaler: Any | None = None


def _clear_cuda_cache() -> None:
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.synchronize()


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
    logger.info("RIFE interpolating %d frames with factor %d", len(frames), factor)
    rife = _get_rife()
    result = list(frames)

    for _ in range(factor.bit_length() - 1):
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


def _loop_video(input_path: Path, output_path: Path, target_duration: float) -> None:
    logger.info("Looping video to %.1fs: %s", target_duration, input_path.name)
    cmd = [
        "ffmpeg",
        "-y",
        "-stream_loop",
        "-1",
        "-i",
        str(input_path),
        "-t",
        str(target_duration),
        "-c",
        "copy",
        str(output_path),
    ]
    subprocess.run(cmd, check=True, capture_output=True)  # noqa: S603


def _calculate_num_frames(target_duration: float | None) -> int:
    if target_duration is None:
        return MAX_FRAMES

    needed_frames = int(target_duration * OUTPUT_FPS)
    return max(MIN_FRAMES, min(needed_frames, MAX_FRAMES))


def _create_static_video(
    image_path: Path,
    output_path: Path,
    target_duration: float | None = None,
) -> Path:
    logger.info("Creating static video (draft mode): %s", image_path.name)

    image = load_image(str(image_path))
    image = image.resize((OUTPUT_WIDTH, OUTPUT_HEIGHT), Image.LANCZOS)

    duration = target_duration or (MAX_FRAMES / OUTPUT_FPS)
    num_frames = int(duration * OUTPUT_FPS)

    logger.info(
        "Creating %d static frames (%.1fs at %dfps)", num_frames, duration, OUTPUT_FPS
    )

    frames = [image] * num_frames
    export_to_video(frames, str(output_path), fps=OUTPUT_FPS)

    logger.info("Draft video complete: %s (%.1fs)", output_path, duration)
    return output_path


def generate_video(  # noqa: PLR0913
    image_path: Path,
    prompt: str,
    output_path: Path,
    target_duration: float | None = None,
    seed: int = 42,
    inference_steps: int = NUM_INFERENCE_STEPS,
    draft_mode: bool = False,
    negative_prompt: str | None = None,
) -> Path:
    if draft_mode:
        return _create_static_video(image_path, output_path, target_duration)

    logger.info("Generating video for: %s", image_path.name)
    logger.debug("Motion prompt: %s", prompt)
    if negative_prompt:
        logger.debug("Negative prompt: %s", negative_prompt)

    pipe = _get_pipeline()
    image = load_image(str(image_path))

    image = _fit_to_target(image, WIDTH, HEIGHT)
    logger.debug("Fitted input image to %dx%d", WIDTH, HEIGHT)

    num_frames = _calculate_num_frames(target_duration)
    logger.info(
        "Generating %d frames for %.1fs target (%d inference steps)",
        num_frames,
        target_duration or 0,
        inference_steps,
    )

    generator = torch.Generator(device="cuda").manual_seed(seed)

    raw_frames = pipe(
        image=image,
        prompt=prompt,
        negative_prompt=negative_prompt,
        height=HEIGHT,
        width=WIDTH,
        num_frames=num_frames,
        num_inference_steps=inference_steps,
        guidance_scale=GUIDANCE_SCALE,
        generator=generator,
    ).frames[0]

    _clear_cuda_cache()

    raw_duration = len(raw_frames) / OUTPUT_FPS
    logger.debug("Raw video: %d frames (%.1fs)", len(raw_frames), raw_duration)

    interp_factor = _calculate_interp_factor(raw_duration, target_duration)
    interp_frames = _interpolate_frames(raw_frames, interp_factor)
    interp_duration = len(interp_frames) / OUTPUT_FPS
    logger.debug(
        "RIFE %dx: %d frames (%.1fs)",
        interp_factor,
        len(interp_frames),
        interp_duration,
    )

    upscaled_frames = _upscale_frames(interp_frames)
    logger.debug("Upscaled to %dx%d", OUTPUT_WIDTH, OUTPUT_HEIGHT)

    _clear_cuda_cache()

    with tempfile.TemporaryDirectory() as tmpdir:
        interpolated_path = Path(tmpdir) / "interpolated.mp4"
        export_to_video(
            upscaled_frames,
            str(interpolated_path),
            fps=OUTPUT_FPS,
            quality=OUTPUT_QUALITY,
            bitrate="10M",
        )

        if target_duration and target_duration > interp_duration:
            _loop_video(interpolated_path, output_path, target_duration)
            logger.info(
                "Final video: %s (%.1fs at %dfps, looped)",
                output_path,
                target_duration,
                OUTPUT_FPS,
            )
        else:
            interpolated_path.rename(output_path)
            logger.info(
                "Final video: %s (%.1fs at %dfps)",
                output_path,
                interp_duration,
                OUTPUT_FPS,
            )

    return output_path


def _calculate_interp_factor(raw_duration: float, target_duration: float | None) -> int:
    if target_duration is None or target_duration <= raw_duration:
        return 1

    needed_factor = target_duration / raw_duration
    for factor in [1, 2, 4]:
        if factor >= needed_factor or factor == MAX_INTERPOLATION_FACTOR:
            return factor
    return MAX_INTERPOLATION_FACTOR
