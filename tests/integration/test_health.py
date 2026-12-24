"""Integration tests for health endpoints."""

from __future__ import annotations


def test_health_includes_runtime_fields(client) -> None:  # type: ignore[no-untyped-def]
    response = client.get("/health")
    data = response.get_json()
    assert data["status"] == "healthy"
    assert data["env"] == "development"
    assert data["version"] == "2.0.0"
    assert data["commit"] == "testdevelop"
    assert "uptime_seconds" in data
    assert "X-Request-ID" in response.headers
    assert "X-Response-Time-Ms" in response.headers


def test_live_and_ready(client) -> None:  # type: ignore[no-untyped-def]
    live = client.get("/health/live")
    ready = client.get("/health/ready")
    assert live.status_code == 200
    assert live.get_json()["status"] == "alive"
    assert ready.status_code == 200
    assert ready.get_json()["status"] == "ready"


def test_request_id_passthrough(client) -> None:  # type: ignore[no-untyped-def]
    response = client.get("/health", headers={"X-Request-ID": "abc-123"})
    assert response.headers["X-Request-ID"] == "abc-123"
