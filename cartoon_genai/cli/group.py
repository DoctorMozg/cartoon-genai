from __future__ import annotations

import asyncio
import logging
from pathlib import Path

import typer

from cartoon_genai.groups.service import create_group, read_prompt_file
from cartoon_genai.groups.storage import list_groups, load_group

logger = logging.getLogger(__name__)

app = typer.Typer(help="Group management commands")


@app.command()
def create(
    name: str = typer.Option(..., "--name", "-n", help="Group name"),
    prompt: Path = typer.Option(..., "--prompt", "-p", help="Path to prompt file"),
) -> None:
    logger.info("Creating group: %s", name)

    user_prompt = read_prompt_file(prompt)
    group = asyncio.run(create_group(user_prompt))

    typer.echo(f"Group created: {group.id}")
    typer.echo(f"  Name: {group.name}")
    typer.echo(f"  Characters: {len(group.characters)}")
    typer.echo(f"  Locations: {len(group.locations)}")


@app.command("list")
def list_all() -> None:
    groups = list_groups()

    if not groups:
        typer.echo("No groups found.")
        return

    typer.echo("Available groups:")
    for group_id in groups:
        typer.echo(f"  - {group_id}")


@app.command()
def show(
    name: str = typer.Argument(..., help="Group name to show"),
) -> None:
    group = load_group(name)

    typer.echo(f"Group: {group.id}")
    typer.echo(f"Name: {group.name}")
    typer.echo("")

    typer.echo("Backstory:")
    typer.echo(f"  Setting: {group.backstory.setting}")
    typer.echo(f"  Era: {group.backstory.era}")
    typer.echo(f"  Tone: {group.backstory.tone}")
    typer.echo(f"  Premise: {group.backstory.premise}")
    typer.echo("")

    typer.echo("Style:")
    typer.echo(f"  Art Direction: {group.style.art_direction}")
    typer.echo(f"  Color Palette: {group.style.color_palette}")
    typer.echo("")

    typer.echo("Characters:")
    for char in group.characters:
        typer.echo(f"  - {char.id}: {char.name}")
        typer.echo(f"    {char.description}")
    typer.echo("")

    typer.echo("Locations:")
    for loc in group.locations:
        typer.echo(f"  - {loc.id}: {loc.name}")
        typer.echo(f"    {loc.description}")

