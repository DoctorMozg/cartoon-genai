from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import typer

from cartoon_genai.project import (
    list_projects,
    load_project,
    load_series,
)
from cartoon_genai.project.service import (
    create_serial_project,
    create_standalone_project,
    read_prompt_file,
)

logger = logging.getLogger(__name__)
app = typer.Typer(help="Project management commands")


@app.command()
def create(
    group: str = typer.Option(..., "--group", "-g", help="Group ID to use"),
    prompt: Path = typer.Option(..., "--prompt", "-p", help="Path to prompt file"),
    standalone: bool = typer.Option(
        False, "--standalone", "-s", help="Standalone mode"
    ),
    name: str | None = typer.Option(
        None, "--name", "-n", help="Project name (standalone)"
    ),
) -> None:
    """Create a new project from a group."""
    logger.info("Creating project from group: %s", group)

    user_prompt = read_prompt_file(prompt)

    if standalone:
        if not name:
            typer.echo("Error: --name required for standalone projects", err=True)
            raise typer.Exit(1)

        project, project_id = asyncio.run(
            create_standalone_project(group, user_prompt, name)
        )
        typer.echo(f"Standalone project created: {project_id}")
    else:
        project, project_id = asyncio.run(create_serial_project(group, user_prompt))
        typer.echo(f"Serial project created: {project_id}")

    typer.echo(f"  Name: {project.name}")
    typer.echo(f"  Group: {project.group}")
    typer.echo(f"  Mode: {project.mode}")


@app.command("list")
def list_cmd() -> None:
    """List all projects."""
    projects = list_projects()

    if not projects:
        typer.echo("No projects found.")
        return

    typer.echo(f"Found {len(projects)} project(s):\n")
    for project_id in projects:
        project = load_project(project_id)
        series = load_series(project_id)

        mode_info = f"[{project.mode}]"
        if series:
            mode_info += f" {series.episode_count} episodes"

        typer.echo(f"  {project_id}: {project.name} {mode_info}")


@app.command()
def show(
    project_id: str = typer.Option(..., "--project", "-p", help="Project ID"),
) -> None:
    """Show project details."""
    project = load_project(project_id)
    series = load_series(project_id)

    typer.echo(f"Project: {project.name}")
    typer.echo(f"  ID: {project_id}")
    typer.echo(f"  Group: {project.group}")
    typer.echo(f"  Mode: {project.mode}")
    typer.echo(f"  Created: {project.created_at}")

    if series:
        typer.echo(f"\nSeries Plan: {series.title}")
        typer.echo(f"  Episodes: {series.episode_count}")
        typer.echo("\n  Arc Phases:")
        for phase_name, phase in series.arc.items():
            typer.echo(f"    {phase_name}: {phase.purpose}")

        typer.echo("\n  Episodes:")
        for ep in series.episodes:
            cliff = f" → {ep.cliffhanger}" if ep.cliffhanger else ""
            typer.echo(f"    {ep.number:02d}. {ep.title} [{ep.tension}]{cliff}")

        if series.secrets:
            typer.echo("\n  Secrets:")
            for secret in series.secrets:
                typer.echo(f"    - {secret.id} (revealed in ep {secret.revealed_in})")
