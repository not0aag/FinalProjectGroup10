"""Health and readiness endpoints."""

from __future__ import annotations

import time
from typing import Any

from flask import Blueprint, current_app, jsonify

from pipeline_board.config import Settings
from pipeline_board.db import fetch_one, get_db

bp = Blueprint("health", __name__)


def _settings() -> Settings:
    settings = current_app.config["SETTINGS"]
    if not isinstance(settings, Settings):
        raise RuntimeError("settings missing from application config")
    return settings


def _uptime_seconds() -> int:
    started = float(current_app.config["STARTED_AT"])
    return max(0, int(time.time() - started))


def health_payload() -> dict[str, Any]:
    settings = _settings()
    return {
        "status": "healthy",
        "env": settings.app_env,
        "version": settings.app_version,
        "commit": settings.git_sha,
        "build_time": settings.build_time,
        "uptime_seconds": _uptime_seconds(),
    }


@bp.get("/health")
def health():  # type: ignore[no-untyped-def]
    return jsonify(health_payload())


@bp.get("/health/live")
def live():  # type: ignore[no-untyped-def]
    settings = _settings()
    return jsonify({"status": "alive", "env": settings.app_env})


@bp.get("/health/ready")
def ready():  # type: ignore[no-untyped-def]
    settings = _settings()
    try:
        row = fetch_one(get_db(), "SELECT 1 AS ok")
        if not row or int(row["ok"]) != 1:
            raise RuntimeError("database probe failed")
    except Exception:
        current_app.logger.exception("readiness check failed")
        return jsonify({"status": "unready", "env": settings.app_env}), 503
    return jsonify({"status": "ready", "env": settings.app_env})
