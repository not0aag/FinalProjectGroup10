"""Unit tests for the Prometheus metrics registry."""

from __future__ import annotations

from pipeline_board.metrics import MetricsRegistry


def test_registry_renders_counters_and_histogram() -> None:
    registry = MetricsRegistry()
    registry.inc_in_progress()
    registry.observe("GET", "/health", 200, 0.012)
    registry.dec_in_progress()
    body = registry.render()
    assert "http_requests_in_progress 0" in body
    assert 'http_requests_total{method="GET",endpoint="/health",status="200"} 1' in body
    assert "http_request_duration_seconds_bucket" in body
    assert 'le="+Inf"' in body
    assert "http_request_duration_seconds_count" in body


def test_track_records_status() -> None:
    registry = MetricsRegistry()
    with registry.track("POST", "/api/v1/services") as status_box:
        status_box["status"] = 201
    body = registry.render()
    assert 'status="201"' in body
