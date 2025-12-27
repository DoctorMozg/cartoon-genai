from __future__ import annotations

import logging

import typer

from cartoon_genai.cli.animate import animate_app
from cartoon_genai.cli.audio import audio_app
from cartoon_genai.cli.episode import app as episode_app
from cartoon_genai.cli.export import export_app
from cartoon_genai.cli.group import app as group_app
from cartoon_genai.cli.models import app as models_app
from cartoon_genai.cli.music import music_app
from cartoon_genai.cli.project import app as project_app
from cartoon_genai.cli.scenes import scenes_app
from cartoon_genai.cli.script import app as script_app
from cartoon_genai.cli.sfx import app as sfx_app
from cartoon_genai.cli.voice import voice_app
from cartoon_genai.settings import settings

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    datefmt="%H:%M:%S",
)

logging.getLogger("httpcore.http11").setLevel(logging.WARNING)
logging.getLogger("httpcore.connection").setLevel(logging.WARNING)
logging.getLogger("anthropic._base_client").setLevel(logging.WARNING)
logging.getLogger("urllib3.connectionpool").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)


app = typer.Typer(name="cartoon", help="Cartoon GenAI - Motion comic generator")

app.add_typer(animate_app, name="animate")
app.add_typer(audio_app, name="audio")
app.add_typer(episode_app, name="episode")
app.add_typer(export_app, name="export")
app.add_typer(group_app, name="group")
app.add_typer(models_app, name="models")
app.add_typer(music_app, name="music")
app.add_typer(project_app, name="project")
app.add_typer(scenes_app, name="scenes")
app.add_typer(script_app, name="script")
app.add_typer(sfx_app, name="sfx")
app.add_typer(voice_app, name="voice")
