from __future__ import annotations

import logging
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import torch
from diffusers import StableVideoDiffusionPipeline
from diffusers.utils import export_to_video, load_image
from huggingface_hub import try_to_load_from_cache
from PIL import Image
from rife_ncnn_vulkan_python import Rife
from super_image import EdsrModel, ImageLoader

from cartoon_genai.diffusion.constants import (
    HEIGHT,
    INTERPOLATION_FACTOR,
    MAX_GUIDANCE_SCALE,
    MIN_GUIDANCE_SCALE,
    MODEL_ID,
    MOTION_BUCKET_ID,
    NUM_FRAMES,
    NUM_INFERENCE_STEPS,
    OUTPUT_FPS,
    OUTPUT_HEIGHT,
    OUTPUT_WIDTH,
    RIFE_MODEL,
    SVD_FPS,
    UPSCALE_FACTOR,
    UPSCALE_MODEL,
    WIDTH,
)

logger = logging.getLogger(__name__)

_pipeline: StableVideoDiffusionPipeline | None = None
_rife: Rife | None = None
_upscaler: Any | None = None


def _is_model_cached() -> bool:
    result = try_to_load_from_cache(MODEL_ID, "model_index.json")
    return result is not None and not isinstance(result, str)


def _get_pipeline() -> StableVideoDiffusionPipeline:
    global _pipeline  # noqa: PLW0603
    if _pipeline is None:
        if not _is_model_cached():
            logger.info("Downloading SVD-XT model (~10GB)... One-time download.")
        else:
            logger.info("Loading SVD-XT model from cache...")

        _pipeline = StableVideoDiffusionPipeline.from_pretrained(
            MODEL_ID,
            torch_dtype=torch.float16,
            variant="fp16",
        )
        _pipeline.to("cuda")
        _pipeline.enable_model_cpu_offload()
        logger.info("SVD-XT model ready")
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


def _upscale_frame(frame: Image.Image) -> Image.Image:
    upscaler = _get_upscaler()
    inputs = ImageLoader.load_image(frame)
    with torch.no_grad():
        preds = upscaler(inputs)
    return _tensor_to_pil(preds)


def _upscale_frames(frames: list[Image.Image]) -> list[Image.Image]:
    logger.info(
        "Upscaling %d frames to %dx%d", len(frames), OUTPUT_WIDTH, OUTPUT_HEIGHT
    )
    upscaled = []
    for i, frame in enumerate(frames):
        up_frame = _upscale_frame(frame)
        up_frame = up_frame.resize((OUTPUT_WIDTH, OUTPUT_HEIGHT), Image.LANCZOS)
        upscaled.append(up_frame)
        if (i + 1) % 20 == 0:
            logger.debug("Upscaled %d/%d frames", i + 1, len(frames))
    logger.debug("Upscaling complete")
    return upscaled


def _interpolate_frames(frames: list[Image.Image], factor: int) -> list[Image.Image]:
    logger.info("RIFE interpolating %d frames with factor %d", len(frames), factor)
    rife = _get_rife()
    result = list(frames)

    for _ in range(factor.bit_length() - 1):
        new_result = []
        for i in range(len(result) - 1):
            new_result.append(result[i])
            interp = rife.process(result[i], result[i + 1])
            new_result.append(interp)
        new_result.append(result[-1])
        result = new_result

    logger.debug("Interpolated to %d frames", len(result))
    return result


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


def generate_video(
    image_path: Path,
    prompt: str,  # noqa: ARG001 - reserved for future video models
    output_path: Path,
    target_duration: float | None = None,
    seed: int = 42,
) -> Path:
    logger.info("Generating video for: %s", image_path.name)

    pipe = _get_pipeline()
    image = load_image(str(image_path))

    image = image.resize((WIDTH, HEIGHT))
    logger.debug("Resized input image to %dx%d", WIDTH, HEIGHT)

    raw_frames = pipe(
        image=image,
        width=WIDTH,
        height=HEIGHT,
        num_frames=NUM_FRAMES,
        num_inference_steps=NUM_INFERENCE_STEPS,
        min_guidance_scale=MIN_GUIDANCE_SCALE,
        max_guidance_scale=MAX_GUIDANCE_SCALE,
        motion_bucket_id=MOTION_BUCKET_ID,
        noise_aug_strength=0.02,
        decode_chunk_size=8,
        generator=torch.Generator(device="cuda").manual_seed(seed),
    ).frames[0]

    raw_duration = len(raw_frames) / SVD_FPS
    logger.debug(
        "Raw video: %d frames at %dfps (%.1fs)", len(raw_frames), SVD_FPS, raw_duration
    )

    interp_frames = _interpolate_frames(raw_frames, INTERPOLATION_FACTOR)
    interp_duration = len(interp_frames) / OUTPUT_FPS
    logger.debug(
        "Interpolated: %d frames at %dfps (%.1fs)",
        len(interp_frames),
        OUTPUT_FPS,
        interp_duration,
    )

    upscaled_frames = _upscale_frames(interp_frames)
    logger.debug("Upscaled to %dx%d", OUTPUT_WIDTH, OUTPUT_HEIGHT)

    with tempfile.TemporaryDirectory() as tmpdir:
        interpolated_path = Path(tmpdir) / "interpolated.mp4"
        export_to_video(upscaled_frames, str(interpolated_path), fps=OUTPUT_FPS)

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
