from __future__ import annotations

import asyncio
from typing import Annotated

import typer

from cartoon_genai.sfx.bubble_generator import generate_library_bubbles
from cartoon_genai.sfx.defaults import get_default_effects
from cartoon_genai.sfx.schemas import SfxLibrary, SfxStyle, SoundEffect
from cartoon_genai.sfx.service import generate_library
from cartoon_genai.sfx.storage import (
    get_sfx_library_path,
    list_sfx_libraries,
    load_sfx_library,
    save_sfx_library,
)

app = typer.Typer(help="SFX library management")


@app.command("create")
def create_library(
    library_id: Annotated[str, typer.Option("--id", "-i", help="Library ID")],
    name: Annotated[str, typer.Option("--name", "-n", help="Display name")],
    style_prefix: Annotated[str, typer.Option("--style", "-s")] = "",
    with_defaults: Annotated[bool, typer.Option("--defaults", "-d")] = True,
) -> None:
    """Create a new SFX library with default effects."""
    effects = get_default_effects() if with_defaults else []
    library = SfxLibrary(
        id=library_id,
        name=name,
        style_prefix=style_prefix,
        effects=effects,
    )
    path = save_sfx_library(library)
    typer.echo(f"✅ Created SFX library: {path}")
    if with_defaults:
        typer.echo(f"   Added {len(effects)} default effects")


@app.command("list")
def list_libraries() -> None:
    """List available SFX libraries."""
    libraries = list_sfx_libraries()

    if not libraries:
        typer.echo("No SFX libraries found")
        return

    typer.echo("\n📦 Available SFX Libraries:\n")
    for lib_id in libraries:
        library = load_sfx_library(lib_id)
        typer.echo(f"  {lib_id}: {library.name} ({len(library.effects)} effects)")


@app.command("show")
def show_library(
    library_id: Annotated[str, typer.Option("--id", "-i", help="Library ID")],
) -> None:
    """Show details of an SFX library."""
    library = load_sfx_library(library_id)

    typer.echo(f"\n🔊 {library.name}\n")
    typer.echo(f"ID: {library.id}")
    if library.style_prefix:
        typer.echo(f"Style: {library.style_prefix}")
    typer.echo(f"\nEffects ({len(library.effects)}):")

    for effect in library.effects:
        audio = "🔊" if effect.audio_file else "⏳"
        bubble = "💬" if effect.bubble_file else ""
        typer.echo(f"  {audio}{bubble} [{effect.style}] {effect.id}: {effect.prompt}")


@app.command("add")
def add_effect(
    library_id: Annotated[str, typer.Option("--id", "-i", help="Library ID")],
    effect_id: Annotated[str, typer.Option("--effect", "-e", help="Effect ID")],
    prompt: Annotated[str, typer.Option("--prompt", "-p", help="Audio prompt")],
    style: Annotated[SfxStyle, typer.Option("--style", "-s")] = "impact",
    duration: Annotated[float, typer.Option("--duration", "-d")] = 5.0,
) -> None:
    """Add an effect to an SFX library."""
    library = load_sfx_library(library_id)

    if any(e.id == effect_id for e in library.effects):
        typer.echo(f"❌ Effect '{effect_id}' already exists")
        raise typer.Exit(1)

    effect = SoundEffect(id=effect_id, prompt=prompt, style=style, duration=duration)
    library.effects.append(effect)
    save_sfx_library(library)
    typer.echo(f"✅ Added effect: {effect_id}")


@app.command("generate")
def generate(
    library_id: Annotated[str, typer.Option("--id", "-i", help="Library ID")],
    force: Annotated[bool, typer.Option("--force", "-f")] = False,
) -> None:
    """Generate all audio SFX for a library."""
    library = load_sfx_library(library_id)
    typer.echo(f"🔊 Generating audio SFX for {library.name}...")

    count = generate_library(library, force=force)
    typer.echo(f"✅ Generated {count} sound effects")


@app.command("bubbles")
def generate_bubbles(
    library_id: Annotated[str, typer.Option("--id", "-i", help="Library ID")],
    force: Annotated[bool, typer.Option("--force", "-f")] = False,
) -> None:
    """Generate visual SFX bubble images for a library."""
    library = load_sfx_library(library_id)
    output_dir = get_sfx_library_path(library_id).parent

    typer.echo(f"💬 Generating bubble images for {library.name}...")

    count = asyncio.run(generate_library_bubbles(library, output_dir, force=force))
    typer.echo(f"✅ Generated {count} bubble images")
