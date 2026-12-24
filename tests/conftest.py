"""Shared pytest fixtures."""

from __future__ import annotations

import os
import socket
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest
from flask import Flask
from pipeline_board import create_app
from pipeline_board.config import Settings
from werkzeug.serving import make_server


def _settings(database_path: str, **overrides: object) -> Settings:
    base = Settings.from_env(database_path=database_path)
    values = {
        "app_env": "development",
        "port": base.port,
        "log_level": "WARNING",
        "app_version": "2.0.0",
        "git_sha": "testdevelop",
        "build_time": "2026-12-24T00:00:00Z",
        "database_path": database_path,
        "secret_key": "test-secret",
        "gunicorn_workers": 1,
        "seed_demo_data": True,
    }
    values.update(overrides)
    return Settings(**values)  # type: ignore[arg-type]


@pytest.fixture()
def db_path(tmp_path: Path) -> str:
    return str(tmp_path / "pipeline_board.db")


@pytest.fixture()
def settings(db_path: str) -> Settings:
    return _settings(db_path)


@pytest.fixture()
def app(settings: Settings) -> Flask:
    application = create_app(settings)
    application.config["TESTING"] = True
    return application


@pytest.fixture()
def client(app: Flask):  # type: ignore[no-untyped-def]
    with app.test_client() as test_client:
        yield test_client


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


@pytest.fixture()
def live_base_url(app: Flask) -> Iterator[str]:
    configured = os.environ.get("BASE_URL", "").strip()
    if configured:
        yield configured.rstrip("/")
        return

    port = _free_port()
    server = make_server("127.0.0.1", port, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        thread.join(timeout=5)
