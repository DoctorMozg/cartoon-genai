from __future__ import annotations

import logging

from cartoon_genai.cli import app
from cartoon_genai.settings import settings

logging.basicConfig(level=settings.log_level)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
