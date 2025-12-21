from __future__ import annotations

import typer

from cartoon_genai.audio.service import (
    generate_episode_audio,
    generate_standalone_audio,
)
from cartoon_genai.project import load_project

audio_app = typer.Typer(name="audio", help="Generate audio for scenes")


@audio_app.command("generate")
def generate(
    project: str = typer.Option(..., "--project", "-p", help="Project ID"),
    episode: int | None = typer.Option(None, "--episode", "-e", help="Episode number"),
    scene: int | None = typer.Option(None, "--scene", "-s", help="Scene ID"),
) -> None:
    """Generate audio for a project episode or standalone script."""
    proj = load_project(project)

    if proj.mode == "serial":
        if episode is None:
            typer.echo("Error: --episode required for serial projects", err=True)
            raise typer.Exit(1)
        typer.echo(f"Generating audio for {project} episode {episode}...")
        generate_episode_audio(project, episode, scene)
    else:
        typer.echo(f"Generating audio for standalone project: {project}...")
        generate_standalone_audio(project, scene)

    typer.echo("Audio generation complete!")
