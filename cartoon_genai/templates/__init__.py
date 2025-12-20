from __future__ import annotations

import logging
from functools import cache
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, Template

logger = logging.getLogger(__name__)

TEMPLATES_DIR = Path(__file__).parent / "files"


class TemplateManager:
    def __init__(self) -> None:
        self._env = Environment(
            loader=FileSystemLoader(TEMPLATES_DIR),
            autoescape=False,  # noqa: S701 - Not HTML, safe for prompts
            trim_blocks=True,
            lstrip_blocks=True,
        )
        logger.debug("TemplateManager initialized with path: %s", TEMPLATES_DIR)

    def get_template(self, name: str) -> Template:
        logger.debug("Loading template: %s", name)
        return self._env.get_template(name)

    def render(self, name: str, **context: object) -> str:
        template = self.get_template(name)
        rendered: str = template.render(**context)
        logger.debug("Rendered template %s with %d context keys", name, len(context))
        return rendered


@cache
def get_template_manager() -> TemplateManager:
    return TemplateManager()


def render_template(name: str, **context: object) -> str:
    return get_template_manager().render(name, **context)
