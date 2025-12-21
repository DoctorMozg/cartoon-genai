from __future__ import annotations

import logging

import typer

from cartoon_genai.animate.service import (
    generate_episode_clips,
    generate_standalone_clips,
)
from cartoon_genai.project import load_project

logger = logging.getLogger(__name__)

animate_app = typer.Typer(help="Video clip generation")


@animate_app.command("generate")
def generate(
    project: str = typer.Option(..., "--project", "-p", help="Project ID"),
    episode: int | None = typer.Option(None, "--episode", "-e", help="Episode number"),
    scene: int | None = typer.Option(None, "--scene", "-s", help="Scene ID"),
) -> None:
    """Generate video clips from scene images using Runway."""
    project_data = load_project(project)

    if project_data.mode == "serial":
        if episode is None:
            typer.echo("Episode number required for serial projects", err=True)
            raise typer.Exit(1)
        generate_episode_clips(project, episode, scene)
    else:
        generate_standalone_clips(project, scene)

    typer.echo("Video clip generation complete")

