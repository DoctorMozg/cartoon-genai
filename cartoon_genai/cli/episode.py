from __future__ import annotations

import asyncio
import logging
import re
from pathlib import Path
from typing import Annotated

import typer

from cartoon_genai.animate.service import (
    generate_episode_clips,
    generate_standalone_clips,
)
from cartoon_genai.audio.constants import (
    AUDIO_DIR,
    AUDIO_EXT,
    DEFAULT_SCENE_END_SILENCE_MS,
    DIALOGUE_SUFFIX,
    SCENE_FILE_PATTERN,
)
from cartoon_genai.audio.service import (
    generate_episode_audio,
    generate_standalone_audio,
    get_duration_ms,
)
from cartoon_genai.export.constants import TRANSITION_DURATION
from cartoon_genai.export.service import export_episode, export_standalone
from cartoon_genai.music.service import (
    generate_episode_music,
    generate_standalone_music,
)
from cartoon_genai.project.constants import PROMPT_FILE
from cartoon_genai.project.storage import get_episode_path, get_project_path
from cartoon_genai.scenes.service import (
    generate_episode_scenes,
    generate_standalone_scenes,
)
from cartoon_genai.script.schemas import ScriptScene
from cartoon_genai.script.schemas.script import EffectScene
from cartoon_genai.script.service import (
    generate_serial_episode,
    generate_standalone_episode,
    read_prompt_file,
)
from cartoon_genai.script.storage import load_script
from cartoon_genai.subtitles.pipeline import (
    generate_episode_subtitles,
    generate_standalone_subtitles,
)

logger = logging.getLogger(__name__)

app = typer.Typer(help="Full episode generation pipeline")

STEP_SCRIPT = 0
STEP_SCENES = 1
STEP_AUDIO = 2
STEP_ANIMATE = 3
STEP_SUBTITLES = 4
STEP_MUSIC = 5
STEP_EXPORT = 6
STEPS = ["script", "scenes", "audio", "animate", "subtitles", "music", "export"]


@app.command("generate")
def generate_full_episode(
    project: Annotated[str, typer.Option("--project", "-p", help="Project ID")],
    episode: Annotated[int | None, typer.Option("--episode", "-e")] = None,
    start_from: Annotated[str, typer.Option("--from", "-f")] = "script",
) -> None:
    """
    Generate full episode pipeline.

    Steps: script → scenes → audio → animate → subtitles → music → export

    Use --from to skip earlier steps:
      --from script    (default) Run all steps
      --from scenes    Skip script, start from scene images
      --from audio     Skip script+scenes, start from audio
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

    if start_idx <= STEP_SCENES:
        typer.echo(f"🎨 Step 2/7: Generating scene images for episode {episode}...")
        asyncio.run(generate_episode_scenes(project, episode))

    if start_idx <= STEP_AUDIO:
        typer.echo(f"🔊 Step 3/7: Generating audio for episode {episode}...")
        generate_episode_audio(project, episode)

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

    if start_idx <= STEP_SCENES:
        typer.echo("🎨 Step 2/7: Generating scene images...")
        asyncio.run(generate_standalone_scenes(project))

    if start_idx <= STEP_AUDIO:
        typer.echo("🔊 Step 3/7: Generating audio...")
        generate_standalone_audio(project)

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


WORDS_PER_SECOND = 2.5
TEXT_PREVIEW_LENGTH = 35
SCENE_SILENCE_SECONDS = DEFAULT_SCENE_END_SILENCE_MS / 1000.0


def _estimate_text_duration(text: str) -> float:
    clean = re.sub(r"\[.*?\]", "", text)
    words = [w for w in clean.split() if w]
    speech_duration = max(1.0, len(words) / WORDS_PER_SECOND)
    return speech_duration + SCENE_SILENCE_SECONDS


def _get_scene_duration(
    scene: ScriptScene,
    audio_dir: Path,
) -> tuple[float, str]:
    if isinstance(scene, EffectScene):
        return scene.duration + SCENE_SILENCE_SECONDS, "script"

    dialogue_audio = audio_dir / (
        f"{SCENE_FILE_PATTERN.format(scene.id)}{DIALOGUE_SUFFIX}{AUDIO_EXT}"
    )
    if dialogue_audio.exists():
        dialogue_ms = get_duration_ms(dialogue_audio)
        return (dialogue_ms / 1000.0) + SCENE_SILENCE_SECONDS, "audio"

    text = getattr(scene, "text", "") or ""
    duration = _estimate_text_duration(text) if text else 1.5
    return duration, "estimate"


@app.command("duration")
def estimate_duration(
    project: Annotated[str, typer.Option("--project", "-p", help="Project ID")],
    episode: Annotated[int | None, typer.Option("--episode", "-e")] = None,
) -> None:
    """Estimate episode duration from script and audio timing."""
    if episode is not None:
        script = load_script(project, episode)
        base_path = get_episode_path(project, episode, script.title)
    else:
        script = load_script(project)
        base_path = get_project_path(project)

    audio_dir = base_path / AUDIO_DIR
    results: list[tuple[int, float, str, str]] = []
    dissolve_count = 0

    for scene in script.scenes:
        duration, source = _get_scene_duration(scene, audio_dir)
        text = (getattr(scene, "text", "") or "")[:TEXT_PREVIEW_LENGTH]
        if len(getattr(scene, "text", "") or "") > TEXT_PREVIEW_LENGTH:
            text += "..."
        results.append((scene.id, duration, source, text))
        if scene.transition == "dissolve":
            dissolve_count += 1

    _print_duration_report(script.title, results, dissolve_count)


def _print_duration_report(
    title: str,
    results: list[tuple[int, float, str, str]],
    dissolve_count: int,
) -> None:
    typer.echo(f"\n📊 Duration estimate for: {title}\n")
    typer.echo(f"{'Scene':<8} {'Duration':>10} {'Source':<12} Text")
    typer.echo("-" * 70)

    total = sum(r[1] for r in results)
    sources = {"audio": 0, "script": 0, "estimate": 0}

    for scene_id, duration, source, text in results:
        sources[source] += 1
        typer.echo(f"{scene_id:<8} {duration:>8.2f}s  {source:<12} {text}")

    final = total - (dissolve_count * TRANSITION_DURATION)
    typer.echo("-" * 70)
    typer.echo(f"\n⏱️  Total: {int(final // 60)}m {final % 60:.1f}s ({final:.1f}s)")
    if dissolve_count:
        typer.echo(f"   (adjusted for {dissolve_count} dissolve overlaps)")
    typer.echo(f"📝 Scenes: {len(results)} total")
    typer.echo(f"   └─ {sources['audio']} from audio")
    typer.echo(f"   └─ {sources['script']} from script")
    typer.echo(f"   └─ {sources['estimate']} estimated")
