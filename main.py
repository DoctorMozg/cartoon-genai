from __future__ import annotations

import logging

from cartoon_genai.cli import app

logging.basicConfig(level=logging.INFO)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
