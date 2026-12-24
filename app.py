"""Compatibility entrypoint used by the original unit tests and local runs."""

from __future__ import annotations

from pipeline_board import create_app
from pipeline_board.config import Settings

app = create_app()


if __name__ == "__main__":
    settings = Settings.from_env()
    app.run(host="0.0.0.0", port=settings.port)
