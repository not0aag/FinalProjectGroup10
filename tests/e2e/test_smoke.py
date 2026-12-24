"""Smoke tests against a live server or container."""

from __future__ import annotations

import pytest
import requests

pytestmark = pytest.mark.smoke


def test_health_endpoint(live_base_url: str) -> None:
    response = requests.get(f"{live_base_url}/health", timeout=5)
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "healthy"
    assert "env" in payload


def test_ready_endpoint(live_base_url: str) -> None:
    response = requests.get(f"{live_base_url}/health/ready", timeout=5)
    assert response.status_code == 200
    assert response.json()["status"] == "ready"
