from __future__ import annotations

from pathlib import Path

import typer

from cartoon_genai.music.service import (
    generate_episode_music,
    generate_standalone_music,
    preview_music,
)
from cartoon_genai.project import load_project

music_app = typer.Typer(name="music", help="Generate background music with MusicGen")


@music_app.command("generate")
def generate(
    project: str = typer.Option(..., "--project", "-p", help="Project ID"),
    episode: int | None = typer.Option(None, "--episode", "-e", help="Episode number"),
    duration: float | None = typer.Option(None, "--duration", "-d", help="Duration in seconds"),
) -> None:
    """Generate background music for a project episode."""
    proj = load_project(project)

    if proj.mode == "serial":
        if episode is None:
            typer.echo("Error: --episode required for serial projects", err=True)
            raise typer.Exit(1)
        typer.echo(f"Generating music for {project} episode {episode}...")
        output = generate_episode_music(project, episode, duration)
    else:
        typer.echo(f"Generating music for standalone project: {project}...")
        output = generate_standalone_music(project, duration)

    typer.echo(f"Music saved to: {output}")


@music_app.command("preview")
def preview(
    prompt: str = typer.Option(..., "--prompt", "-m", help="Music prompt"),
    output: Path = typer.Option(Path("preview_music.wav"), "--output", "-o", help="Output file"),
    duration: float = typer.Option(22.0, "--duration", "-d", help="Duration in seconds"),
) -> None:
    """Preview music generation with a custom prompt."""
    typer.echo(f"Generating {duration}s preview...")
    result = preview_music(prompt, output, duration)
    typer.echo(f"Preview saved to: {result}")

