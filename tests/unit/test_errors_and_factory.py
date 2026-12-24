"""Additional coverage for factory helpers and error paths."""

from __future__ import annotations

from pipeline_board.config import Settings
from pipeline_board.errors import error_body
from pipeline_board.openapi import build_spec


def test_error_body_includes_details() -> None:
    payload = error_body("validation_error", "bad", [{"field": "name", "message": "required"}])
    assert payload["error"]["details"][0]["field"] == "name"


def test_openapi_version() -> None:
    spec = build_spec("2.0.0")
    assert spec["info"]["version"] == "2.0.0"


def test_create_app_without_seed(tmp_path) -> None:  # type: ignore[no-untyped-def]
    settings = Settings(
        app_env="testing",
        port=8000,
        log_level="WARNING",
        app_version="2.0.0",
        git_sha="abc",
        build_time="now",
        database_path=str(tmp_path / "empty.db"),
        secret_key="x",
        gunicorn_workers=1,
        seed_demo_data=False,
    )
    from pipeline_board import create_app

    app = create_app(settings)
    client = app.test_client()
    listing = client.get("/api/v1/services")
    assert listing.get_json()["pagination"]["total"] == 0
    health = client.get("/health")
    assert health.get_json()["env"] == "testing"
