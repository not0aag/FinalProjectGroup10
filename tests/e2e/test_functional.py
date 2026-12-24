"""Functional HTTP tests against a live server or container."""

from __future__ import annotations

import requests


def test_home_endpoint(live_base_url: str) -> None:
    response = requests.get(f"{live_base_url}/", timeout=5)
    assert response.status_code == 200
    assert "Hello from CI/CD Project" in response.text
    assert "Pipeline Status Board" in response.text


def test_api_and_docs(live_base_url: str) -> None:
    docs = requests.get(f"{live_base_url}/api/docs", timeout=5)
    spec = requests.get(f"{live_base_url}/api/openapi.json", timeout=5)
    services = requests.get(f"{live_base_url}/api/v1/services", timeout=5)
    assert docs.status_code == 200
    assert spec.status_code == 200
    assert spec.json()["openapi"].startswith("3.")
    assert services.status_code == 200
    assert services.json()["pagination"]["total"] >= 1
