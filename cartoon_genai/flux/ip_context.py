"""Global context for passing image embeddings to attention processors."""

from __future__ import annotations

import torch

# Global storage for image embeddings during generation
_current_image_emb: torch.Tensor | None = None


def set_image_emb(emb: torch.Tensor | None) -> None:
    """Set the image embedding for the current generation."""
    global _current_image_emb  # noqa: PLW0603
    _current_image_emb = emb


def get_image_emb() -> torch.Tensor | None:
    """Get the current image embedding."""
    return _current_image_emb


def clear_image_emb() -> None:
    """Clear the image embedding after generation."""
    global _current_image_emb  # noqa: PLW0603
    _current_image_emb = None
