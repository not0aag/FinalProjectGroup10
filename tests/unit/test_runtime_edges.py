"""Cover remaining runtime edge cases."""

from __future__ import annotations

import logging
import sqlite3

import pytest
from pipeline_board.db import connect, row_to_dict, transaction
from pipeline_board.logging import JsonFormatter


def test_row_to_dict_none() -> None:
    assert row_to_dict(None) is None


def test_transaction_rolls_back(tmp_path) -> None:  # type: ignore[no-untyped-def]
    path = str(tmp_path / "tx.db")
    connection = connect(path)
    connection.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")
    connection.commit()
    with pytest.raises(sqlite3.IntegrityError), transaction(connection):
        connection.execute("INSERT INTO items (id, name) VALUES (1, 'a')")
        connection.execute("INSERT INTO items (id, name) VALUES (1, 'b')")
    count = connection.execute("SELECT COUNT(*) FROM items").fetchone()
    assert count is not None and int(count[0]) == 0
    connection.close()


def test_json_formatter_includes_exception() -> None:
    try:
        raise RuntimeError("boom")
    except RuntimeError:
        record = logging.LogRecord(
            name="test",
            level=logging.ERROR,
            pathname=__file__,
            lineno=1,
            msg="failed",
            args=(),
            exc_info=True,
        )
        import sys

        record.exc_info = sys.exc_info()
    payload = JsonFormatter().format(record)
    assert "boom" in payload


def test_readiness_failure(app, client, monkeypatch: pytest.MonkeyPatch) -> None:  # type: ignore[no-untyped-def]
    def boom(*_args, **_kwargs):  # type: ignore[no-untyped-def]
        raise RuntimeError("db down")

    monkeypatch.setattr("pipeline_board.blueprints.health.fetch_one", boom)
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.get_json()["status"] == "unready"


def test_unexpected_error_handlers(app) -> None:  # type: ignore[no-untyped-def]
    @app.get("/boom-json")
    def boom_json():  # type: ignore[no-untyped-def]
        raise RuntimeError("explode")

    @app.get("/boom-html")
    def boom_html():  # type: ignore[no-untyped-def]
        raise RuntimeError("explode")

    client = app.test_client()
    json_response = client.get("/boom-json", headers={"Accept": "application/json"})
    assert json_response.status_code == 500
    assert json_response.get_json()["error"]["code"] == "internal_error"

    html_response = client.get("/boom-html", headers={"Accept": "text/html"})
    assert html_response.status_code == 500
    assert b"Internal server error" in html_response.data


def test_invalid_settings_on_dashboard(app) -> None:  # type: ignore[no-untyped-def]
    app.config["SETTINGS"] = "broken"
    client = app.test_client()
    response = client.get("/dashboard", headers={"Accept": "text/html"})
    assert response.status_code == 500
