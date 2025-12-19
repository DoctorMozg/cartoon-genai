from __future__ import annotations

import logging

import typer
from anthropic import Anthropic

from cartoon_genai.settings import settings

logger = logging.getLogger(__name__)

app = typer.Typer(help="Model management commands")


@app.command("list")
def list_models() -> None:
    logger.info("Fetching available Anthropic models")

    client = Anthropic(api_key=settings.anthropic_api_key)
    models = client.models.list()

    typer.echo("Available Anthropic models:")
    typer.echo("-" * 40)

    for model in models.data:
        typer.echo(f"  {model.id}")

    logger.info("Listed %d models", len(models.data))

