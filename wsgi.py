"""WSGI entrypoint for gunicorn."""

from __future__ import annotations

from pipeline_board import create_app

app = create_app()
