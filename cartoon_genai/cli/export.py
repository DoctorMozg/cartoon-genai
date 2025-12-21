from __future__ import annotations

import logging

import typer

from cartoon_genai.export.service import export_episode, export_standalone
from cartoon_genai.project import load_project

logger = logging.getLogger(__name__)

export_app = typer.Typer(help="Final video export")


@export_app.command("run")
def run(
    project: str = typer.Option(..., "--project", "-p", help="Project ID"),
    episode: int | None = typer.Option(None, "--episode", "-e", help="Episode number"),
) -> None:
    """Export final video from clips and audio."""
    project_data = load_project(project)

    if project_data.mode == "serial":
        if episode is None:
            typer.echo("Episode number required for serial projects", err=True)
            raise typer.Exit(1)
        output = export_episode(project, episode)
    else:
        output = export_standalone(project)

    typer.echo(f"Exported: {output}")

