"""Integration tests for OpenAPI and Prometheus metrics."""

from __future__ import annotations


def test_openapi_document(client) -> None:  # type: ignore[no-untyped-def]
    response = client.get("/api/openapi.json")
    assert response.status_code == 200
    spec = response.get_json()
    assert spec["openapi"].startswith("3.")
    assert "/api/v1/services" in spec["paths"]
    assert "/api/v1/deployments" in spec["paths"]
    assert "/health/ready" in spec["paths"]


def test_metrics_output(client) -> None:  # type: ignore[no-untyped-def]
    client.get("/health")
    response = client.get("/metrics")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "http_requests_total" in body
    assert "http_request_duration_seconds" in body
    assert 'endpoint="/health"' in body
