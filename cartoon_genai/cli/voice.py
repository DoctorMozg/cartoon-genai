from __future__ import annotations

import typer

from cartoon_genai.commons.elevenlabs import get_elevenlabs_client
from cartoon_genai.commons.voices import load_voices, save_voices

voice_app = typer.Typer(name="voice", help="Manage ElevenLabs voices")


@voice_app.command("list")
def list_voices() -> None:
    """List voices from local library."""
    voices = load_voices()

    if not voices:
        typer.echo("No voices in library. Run 'cartoon voice refresh' first.")
        raise typer.Exit(1)

    typer.echo(f"Found {len(voices)} voices:\n")
    typer.echo(f"{'VOICE_ID':<26} | {'NAME':<15} | {'DESCRIPTION':<30}")
    typer.echo("-" * 80)

    for v in voices:
        desc = v.description[:30] if v.description else ""
        typer.echo(f"{v.voice_id:<26} | {v.name:<15} | {desc}")


@voice_app.command("refresh")
def refresh_voices() -> None:
    """Fetch voices from ElevenLabs and save to library."""
    client = get_elevenlabs_client()

    typer.echo("Fetching voices from ElevenLabs...")
    voices = client.list_voices()

    path = save_voices(voices)
    typer.echo(f"Saved {len(voices)} voices to {path}")


@voice_app.command("design")
def design_voice(
    name: str = typer.Option(..., "--name", "-n", help="Name for the new voice"),
    description: str = typer.Option(
        ..., "--description", "-d", help="Voice description"
    ),
) -> None:
    """Design a new voice from text description."""
    client = get_elevenlabs_client()

    typer.echo(f"Designing voice: {name}")
    typer.echo(f"Description: {description}")

    voice = client.design_voice(description=description, name=name)

    typer.echo("\nVoice created!")
    typer.echo(f"  ID: {voice.voice_id}")
    typer.echo(f"  Name: {voice.name}")
    typer.echo("\nAdd to group.yaml:")
    typer.echo(f'  voice_id: "{voice.voice_id}"')
