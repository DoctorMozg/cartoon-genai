from __future__ import annotations

import asyncio

import typer

from cartoon_genai.project import load_project
from cartoon_genai.scenes.service import (
    generate_episode_scenes,
    generate_standalone_scenes,
)

scenes_app = typer.Typer(name="scenes", help="Generate scene images")


@scenes_app.command("generate")
def generate(
    project: str = typer.Option(..., "--project", "-p", help="Project ID"),
    episode: int | None = typer.Option(None, "--episode", "-e", help="Episode number"),
    scene: int | None = typer.Option(None, "--scene", "-s", help="Scene ID"),
) -> None:
    """Generate scene images for a project episode or standalone script."""
    proj = load_project(project)

    if proj.mode == "serial":
        if episode is None:
            typer.echo("Error: --episode required for serial projects", err=True)
            raise typer.Exit(1)
        typer.echo(f"Generating scenes for {project} episode {episode}...")
        asyncio.run(generate_episode_scenes(project, episode, scene))
    else:
        typer.echo(f"Generating scenes for standalone project: {project}...")
        asyncio.run(generate_standalone_scenes(project, scene))

    typer.echo("Scene generation complete!")
