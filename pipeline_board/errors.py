"""Consistent JSON error helpers."""

from __future__ import annotations

from typing import Any

from flask import Flask, jsonify, request
from werkzeug.exceptions import HTTPException


def error_body(
    code: str,
    message: str,
    details: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"error": {"code": code, "message": message}}
    if details:
        payload["error"]["details"] = details
    return payload


def wants_json() -> bool:
    path = request.path or ""
    if path.startswith("/api/") or path.startswith("/health") or path == "/metrics":
        return True
    accept = request.accept_mimetypes
    return bool(accept["application/json"] >= accept["text/html"])


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):  # type: ignore[no-untyped-def]
        status = exc.code or 500
        code = {
            400: "bad_request",
            404: "not_found",
            405: "method_not_allowed",
            409: "conflict",
            415: "unsupported_media_type",
            422: "validation_error",
        }.get(status, "http_error")
        if wants_json() or (request.path or "").startswith("/api/"):
            response = jsonify(error_body(code, exc.description or exc.name))
            response.status_code = status
            return response
        return (
            (
                "<!doctype html><title>Error</title>"
                f"<h1>{status}</h1><p>{exc.description or exc.name}</p>"
            ),
            status,
            {"Content-Type": "text/html; charset=utf-8"},
        )

    @app.errorhandler(Exception)
    def handle_unexpected(exc: Exception):  # type: ignore[no-untyped-def]
        app.logger.exception("unhandled error: %s", exc)
        if wants_json():
            response = jsonify(error_body("internal_error", "An unexpected error occurred"))
            response.status_code = 500
            return response
        return (
            "<!doctype html><title>Error</title><h1>500</h1><p>Internal server error</p>",
            500,
            {"Content-Type": "text/html; charset=utf-8"},
        )
