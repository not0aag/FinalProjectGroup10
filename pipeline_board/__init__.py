"""Application factory for the Pipeline Status Board."""

from __future__ import annotations

import time
import uuid
from typing import Any

from flask import Flask, g, jsonify, request

from pipeline_board import db
from pipeline_board.blueprints import dashboard, health
from pipeline_board.blueprints import metrics as metrics_bp
from pipeline_board.blueprints.api import bp as api_bp
from pipeline_board.config import Settings
from pipeline_board.errors import register_error_handlers
from pipeline_board.logging import configure_logging, request_id_ctx
from pipeline_board.metrics import REGISTRY
from pipeline_board.openapi import build_spec
from pipeline_board.seed import seed_if_empty


def create_app(settings: Settings | None = None) -> Flask:
    """Create and configure the Flask application."""
    resolved = settings or Settings.from_env()
    configure_logging(resolved.log_level)

    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config["SETTINGS"] = resolved
    app.config["DATABASE_PATH"] = resolved.database_path
    app.config["SECRET_KEY"] = resolved.secret_key
    app.config["STARTED_AT"] = time.time()
    app.config["JSON_SORT_KEYS"] = False

    db.init_db(resolved.database_path)
    if resolved.seed_demo_data:
        seed_if_empty(resolved.database_path)
    db.init_app(app)

    app.register_blueprint(dashboard.bp)
    app.register_blueprint(health.bp)
    app.register_blueprint(metrics_bp.bp)
    app.register_blueprint(api_bp)

    @app.get("/api/openapi.json")
    def openapi_spec():  # type: ignore[no-untyped-def]
        return jsonify(build_spec(resolved.app_version))

    register_error_handlers(app)
    _register_request_hooks(app)
    return app


def _register_request_hooks(app: Flask) -> None:
    @app.before_request
    def assign_request_context() -> None:
        incoming = request.headers.get("X-Request-ID", "").strip()
        request_id = incoming or uuid.uuid4().hex
        g.request_id = request_id
        g.request_started = time.perf_counter()
        request_id_ctx.set(request_id)
        REGISTRY.inc_in_progress()

    @app.after_request
    def record_metrics(response: Any) -> Any:
        started = float(getattr(g, "request_started", time.perf_counter()))
        duration = time.perf_counter() - started
        endpoint = request.url_rule.rule if request.url_rule is not None else request.path
        REGISTRY.observe(request.method, endpoint, response.status_code, duration)
        REGISTRY.dec_in_progress()
        response.headers["X-Request-ID"] = getattr(g, "request_id", "-")
        response.headers["X-Response-Time-Ms"] = f"{duration * 1000:.2f}"
        return response

    @app.teardown_request
    def finish_metrics(_exc: BaseException | None) -> None:
        # after_request always runs for handled responses; this is a safety net
        # if a request fails before a response is produced.
        if getattr(g, "metrics_closed", False):
            return
        if hasattr(g, "request_started") and not hasattr(g, "request_id"):
            REGISTRY.dec_in_progress()
