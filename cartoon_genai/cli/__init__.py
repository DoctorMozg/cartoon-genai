from __future__ import annotations

import typer

from cartoon_genai.cli.models import app as models_app

app = typer.Typer(name="cartoon", help="Cartoon GenAI - Motion comic generator")

app.add_typer(models_app, name="models")
