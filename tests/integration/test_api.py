"""Integration tests for the versioned REST API."""

from __future__ import annotations


def test_summary_and_seeded_lists(client) -> None:  # type: ignore[no-untyped-def]
    summary = client.get("/api/v1/summary")
    assert summary.status_code == 200
    payload = summary.get_json()
    assert payload["services"]["total"] == 4
    assert payload["builds"]["total"] == 8

    services = client.get("/api/v1/services")
    assert services.status_code == 200
    body = services.get_json()
    assert body["pagination"]["total"] == 4
    assert len(body["data"]) == 4


def test_service_filters_and_pagination(client) -> None:  # type: ignore[no-untyped-def]
    filtered = client.get("/api/v1/services?status=degraded")
    assert filtered.status_code == 200
    assert filtered.get_json()["pagination"]["total"] == 1

    search = client.get("/api/v1/services?q=checkout")
    assert search.get_json()["data"][0]["slug"] == "checkout-api"

    page = client.get("/api/v1/services?page=1&per_page=2")
    assert len(page.get_json()["data"]) == 2
    assert page.get_json()["pagination"]["pages"] == 2


def test_get_service_and_404(client) -> None:  # type: ignore[no-untyped-def]
    ok = client.get("/api/v1/services/1")
    assert ok.status_code == 200
    missing = client.get("/api/v1/services/999")
    assert missing.status_code == 404
    assert missing.get_json()["error"]["code"] == "not_found"


def test_create_service_validation_and_conflict(client) -> None:  # type: ignore[no-untyped-def]
    invalid = client.post("/api/v1/services", json={"name": ""})
    assert invalid.status_code == 400
    assert invalid.get_json()["error"]["code"] == "validation_error"

    created = client.post(
        "/api/v1/services",
        json={
            "name": "Search API",
            "slug": "search-api",
            "description": "Demo",
            "owner": "search",
            "status": "operational",
        },
    )
    assert created.status_code == 201
    assert created.headers["Location"].endswith("/api/v1/services/5")

    conflict = client.post(
        "/api/v1/services",
        json={"name": "Search API", "slug": "search-api"},
    )
    assert conflict.status_code == 409
    assert conflict.get_json()["error"]["code"] == "conflict"


def test_builds_crud_and_filters(client) -> None:  # type: ignore[no-untyped-def]
    listed = client.get("/api/v1/builds?status=failed&branch=staging")
    assert listed.status_code == 200
    assert listed.get_json()["pagination"]["total"] >= 1

    created = client.post(
        "/api/v1/builds",
        json={
            "service_id": 1,
            "commit_sha": "abcdef1",
            "branch": "feature/board",
            "status": "success",
        },
    )
    assert created.status_code == 201
    build_id = created.get_json()["id"]
    fetched = client.get(f"/api/v1/builds/{build_id}")
    assert fetched.status_code == 200
    assert fetched.get_json()["commit_sha"] == "abcdef1"

    missing = client.get("/api/v1/builds/999")
    assert missing.status_code == 404

    bad = client.post("/api/v1/builds", json={"service_id": 1, "commit_sha": "zz", "branch": ""})
    assert bad.status_code == 400


def test_deployments_crud_and_filters(client) -> None:  # type: ignore[no-untyped-def]
    listed = client.get("/api/v1/deployments?environment=production")
    assert listed.status_code == 200
    assert listed.get_json()["pagination"]["total"] >= 1

    created = client.post(
        "/api/v1/deployments",
        json={
            "service_id": 1,
            "build_id": 1,
            "environment": "staging",
            "status": "success",
            "version": "2.0.1",
        },
    )
    assert created.status_code == 201
    deployment_id = created.get_json()["id"]
    fetched = client.get(f"/api/v1/deployments/{deployment_id}")
    assert fetched.get_json()["version"] == "2.0.1"

    missing = client.get("/api/v1/deployments/999")
    assert missing.status_code == 404

    bad_env = client.post(
        "/api/v1/deployments",
        json={"service_id": 1, "environment": "qa", "version": "1"},
    )
    assert bad_env.status_code == 400


def test_api_method_not_allowed_and_media_type(client) -> None:  # type: ignore[no-untyped-def]
    method = client.delete("/api/v1/services")
    assert method.status_code == 405
    assert method.get_json()["error"]["code"] == "method_not_allowed"

    media = client.post("/api/v1/services", data="nope", content_type="text/plain")
    assert media.status_code == 415


def test_invalid_query_params(client) -> None:  # type: ignore[no-untyped-def]
    page = client.get("/api/v1/services?page=0")
    assert page.status_code == 400
    status = client.get("/api/v1/builds?status=nope")
    assert status.status_code == 400
    env = client.get("/api/v1/deployments?environment=qa")
    assert env.status_code == 400
    service_id = client.get("/api/v1/builds?service_id=abc")
    assert service_id.status_code == 400
