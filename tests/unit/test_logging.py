"""Unit tests for structured logging helpers."""

from __future__ import annotations

import json
import logging

from pipeline_board.logging import JsonFormatter, configure_logging, request_id_ctx


def test_json_formatter_includes_request_id() -> None:
    request_id_ctx.set("req-123")
    record = logging.LogRecord(
        name="test",
        level=logging.INFO,
        pathname=__file__,
        lineno=1,
        msg="hello %s",
        args=("world",),
        exc_info=None,
    )
    record.extra_fields = {"path": "/health"}  # type: ignore[attr-defined]
    payload = json.loads(JsonFormatter().format(record))
    assert payload["message"] == "hello world"
    assert payload["request_id"] == "req-123"
    assert payload["path"] == "/health"


def test_configure_logging_sets_level() -> None:
    configure_logging("ERROR")
    assert logging.getLogger().level == logging.ERROR
