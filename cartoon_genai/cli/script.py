from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import typer

from cartoon_genai.project import load_project, load_series
from cartoon_genai.project.constants import PROMPT_FILE
from cartoon_genai.project.storage import get_project_path
from cartoon_genai.script.schemas.script import DialogueScene, EstablishingScene
from cartoon_genai.script.service import (
    generate_serial_episode,
    generate_standalone_episode,
    read_prompt_file,
)
from cartoon_genai.script.storage import load_script

logger = logging.getLogger(__name__)
app = typer.Typer(help="Script generation commands")


@app.command()
def generate(
    project_id: str = typer.Option(..., "--project", "-p", help="Project ID"),
    episode: int | None = typer.Option(None, "--episode", "-e", help="Episode number"),
    prompt: Path | None = typer.Option(None, "--prompt", help="Custom prompt file"),
) -> None:
    """Generate a script for an episode or standalone project."""
    logger.info("Generating script for project: %s", project_id)

    project = load_project(project_id)

    if project.mode == "serial":
        if episode is None:
            typer.echo("Error: --episode required for serial projects", err=True)
            raise typer.Exit(1)

        user_prompt = None
        if prompt:
            user_prompt = read_prompt_file(prompt)

        script = asyncio.run(generate_serial_episode(project_id, episode, user_prompt))
        typer.echo(f"Script generated: Episode {episode} - {script.title}")
    else:
        if prompt:
            user_prompt = read_prompt_file(prompt)
        else:
            prompt_path = get_project_path(project_id) / PROMPT_FILE
            if prompt_path.exists():
                user_prompt = read_prompt_file(prompt_path)
            else:
                typer.echo(
                    "Error: No prompt found. Use --prompt or create prompt.txt",
                    err=True,
                )
                raise typer.Exit(1)

        script = asyncio.run(generate_standalone_episode(project_id, user_prompt))
        typer.echo(f"Script generated: {script.title}")

    typer.echo(f"  Scenes: {len(script.scenes)}")


@app.command()
def show(
    project_id: str = typer.Option(..., "--project", "-p", help="Project ID"),
    episode: int | None = typer.Option(None, "--episode", "-e", help="Episode number"),
) -> None:
    """Show script details."""
    project = load_project(project_id)

    if project.mode == "serial" and episode is None:
        series = load_series(project_id)
        if series:
            typer.echo(f"Series: {series.title}")
            typer.echo(f"Episodes: {series.episode_count}")
            typer.echo("\nUse --episode N to view specific episode script")
        return

    script = load_script(project_id, episode)

    typer.echo(f"Script: {script.title}")
    typer.echo(f"  Group: {script.group}")
    typer.echo(f"  Mode: {script.mode}")
    if script.episode_number:
        typer.echo(f"  Episode: {script.episode_number}")
    typer.echo(f"  Scenes: {len(script.scenes)}")

    typer.echo("\nScenes:")
    for scene in script.scenes:
        if isinstance(scene, DialogueScene):
            typer.echo(f"\n  [{scene.id}] {scene.location} - {scene.character}")
            typer.echo(f'      "{scene.text}"')
        elif isinstance(scene, EstablishingScene):
            typer.echo(f"\n  [{scene.id}] {scene.location} - establishing")
            typer.echo(f'      "{scene.text}"')
        else:
            typer.echo(f"\n  [{scene.id}] {scene.location} - effect")
        typer.echo(f"      Visual: {scene.visual_prompt[:60]}...")
        typer.echo(f"      Motion: {scene.motion_prompt[:40]}...")
        typer.echo(f"      → {scene.transition}")


@app.command()
def story(
    project_id: str = typer.Option(..., "--project", "-p", help="Project ID"),
    episode: int | None = typer.Option(None, "--episode", "-e", help="Episode number"),
) -> None:
    """Print the story narrative from scene descriptions."""
    project = load_project(project_id)

    if project.mode == "serial" and episode is None:
        typer.echo("Error: --episode required for serial projects", err=True)
        raise typer.Exit(1)

    try:
        script = load_script(project_id, episode)
    except FileNotFoundError:
        typer.echo("Error: Script not found.", err=True)
        raise typer.Exit(1)

    typer.echo(f"Story: {script.title}")
    if script.episode_number:
        typer.echo(f"Episode: {script.episode_number}")
    typer.echo("")

    for scene in script.scenes:
        if scene.description:
            typer.echo(scene.description.strip())
            typer.echo("")
