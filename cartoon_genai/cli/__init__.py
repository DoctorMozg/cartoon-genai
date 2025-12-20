from __future__ import annotations

import typer

from cartoon_genai.cli.group import app as group_app
from cartoon_genai.cli.models import app as models_app

app = typer.Typer(name="cartoon", help="Cartoon GenAI - Motion comic generator")

app.add_typer(group_app, name="group")
app.add_typer(models_app, name="models")
