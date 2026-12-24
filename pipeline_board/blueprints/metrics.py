"""Prometheus metrics endpoint."""

from __future__ import annotations

from flask import Blueprint, Response

from pipeline_board.metrics import REGISTRY

bp = Blueprint("metrics", __name__)


@bp.get("/metrics")
def metrics() -> Response:
    return Response(REGISTRY.render(), mimetype="text/plain; version=0.0.4")
