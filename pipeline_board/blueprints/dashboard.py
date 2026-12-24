"""Server-rendered dashboard and API docs."""

from __future__ import annotations

from flask import Blueprint, current_app, redirect, render_template, url_for

from pipeline_board.blueprints.health import health_payload
from pipeline_board.config import Settings

bp = Blueprint("dashboard", __name__)


def _settings() -> Settings:
    settings = current_app.config["SETTINGS"]
    if not isinstance(settings, Settings):
        raise RuntimeError("settings missing from application config")
    return settings


@bp.get("/")
@bp.get("/dashboard")
def dashboard():  # type: ignore[no-untyped-def]
    settings = _settings()
    return render_template(
        "dashboard.html",
        settings=settings,
        health=health_payload(),
        greeting="Hello from CI/CD Project",
    )


@bp.get("/api/docs")
def api_docs():  # type: ignore[no-untyped-def]
    settings = _settings()
    return render_template("docs.html", settings=settings)


@bp.get("/favicon.ico")
def favicon():  # type: ignore[no-untyped-def]
    return redirect(url_for("static", filename="favicon.svg"))
