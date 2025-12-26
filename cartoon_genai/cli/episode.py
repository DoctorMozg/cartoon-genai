from __future__ import annotations

import asyncio
import logging
from typing import Annotated

import typer

from cartoon_genai.animate.service import (
    generate_episode_clips,
    generate_standalone_clips,
)
from cartoon_genai.audio.service import (
    generate_episode_audio,
    generate_standalone_audio,
)
from cartoon_genai.export.service import export_episode, export_standalone
from cartoon_genai.music.service import (
    generate_episode_music,
    generate_standalone_music,
)
from cartoon_genai.project.constants import PROMPT_FILE
from cartoon_genai.project.storage import get_project_path
from cartoon_genai.scenes.service import (
    generate_episode_scenes,
    generate_standalone_scenes,
)
from cartoon_genai.script.service import (
    generate_serial_episode,
    generate_standalone_episode,
    read_prompt_file,
)
from cartoon_genai.subtitles.pipeline import (
    generate_episode_subtitles,
    generate_standalone_subtitles,
)

logger = logging.getLogger(__name__)

app = typer.Typer(help="Full episode generation pipeline")

STEP_SCRIPT = 0
STEP_AUDIO = 1
STEP_SCENES = 2
STEP_ANIMATE = 3
STEP_SUBTITLES = 4
STEP_MUSIC = 5
STEP_EXPORT = 6
STEPS = ["script", "audio", "scenes", "animate", "subtitles", "music", "export"]


@app.command("generate")
def generate_full_episode(
    project: Annotated[str, typer.Option("--project", "-p", help="Project ID")],
    episode: Annotated[int | None, typer.Option("--episode", "-e")] = None,
    start_from: Annotated[str, typer.Option("--from", "-f")] = "script",
) -> None:
    """
    Generate full episode pipeline.

    Steps: script → audio → scenes → animate → subtitles → music → export

    Use --from to skip earlier steps:
      --from script    (default) Run all steps
      --from audio     Skip script, start from audio
      --from scenes    Skip script+audio, start from scene images
      --from animate   Skip to video clips only
      --from subtitles Skip to subtitle overlay only
      --from music     Skip to background music only
      --from export    Skip all, only export final video

    Each step automatically skips items that already exist (resume-friendly).
    """
    start_idx = STEPS.index(start_from) if start_from in STEPS else STEP_SCRIPT

    typer.echo(f"🎬 Generating episode for {project} (starting from {start_from})")

    if episode is not None:
        _run_pipeline_series(project, episode, start_idx)
    else:
        _run_pipeline_standalone(project, start_idx)

    typer.echo("✅ Episode generation complete!")


def _run_pipeline_series(project: str, episode: int, start_idx: int) -> None:
    if start_idx <= STEP_SCRIPT:
        typer.echo(f"📝 Step 1/7: Generating script for episode {episode}...")
        asyncio.run(generate_serial_episode(project, episode))

    if start_idx <= STEP_AUDIO:
        typer.echo(f"🔊 Step 2/7: Generating audio for episode {episode}...")
        generate_episode_audio(project, episode)

    if start_idx <= STEP_SCENES:
        typer.echo(f"🎨 Step 3/7: Generating scene images for episode {episode}...")
        asyncio.run(generate_episode_scenes(project, episode))

    if start_idx <= STEP_ANIMATE:
        typer.echo(f"🎥 Step 4/7: Generating video clips for episode {episode}...")
        generate_episode_clips(project, episode)

    if start_idx <= STEP_SUBTITLES:
        typer.echo(f"💬 Step 5/7: Adding subtitles for episode {episode}...")
        generate_episode_subtitles(project, episode)

    if start_idx <= STEP_MUSIC:
        typer.echo(f"🎵 Step 6/7: Generating background music for episode {episode}...")
        generate_episode_music(project, episode)

    if start_idx <= STEP_EXPORT:
        typer.echo(f"📦 Step 7/7: Exporting final video for episode {episode}...")
        export_episode(project, episode)


def _run_pipeline_standalone(project: str, start_idx: int) -> None:
    if start_idx <= STEP_SCRIPT:
        typer.echo("📝 Step 1/7: Generating script...")
        prompt_path = get_project_path(project) / PROMPT_FILE
        if prompt_path.exists():
            user_prompt = read_prompt_file(prompt_path)
            asyncio.run(generate_standalone_episode(project, user_prompt))
        else:
            typer.echo("⚠️  No prompt.txt found, skipping script generation")

    if start_idx <= STEP_AUDIO:
        typer.echo("🔊 Step 2/7: Generating audio...")
        generate_standalone_audio(project)

    if start_idx <= STEP_SCENES:
        typer.echo("🎨 Step 3/7: Generating scene images...")
        asyncio.run(generate_standalone_scenes(project))

    if start_idx <= STEP_ANIMATE:
        typer.echo("🎥 Step 4/7: Generating video clips...")
        generate_standalone_clips(project)

    if start_idx <= STEP_SUBTITLES:
        typer.echo("💬 Step 5/7: Adding subtitles...")
        generate_standalone_subtitles(project)

    if start_idx <= STEP_MUSIC:
        typer.echo("🎵 Step 6/7: Generating background music...")
        generate_standalone_music(project)

    if start_idx <= STEP_EXPORT:
        typer.echo("📦 Step 7/7: Exporting final video...")
        export_standalone(project)
