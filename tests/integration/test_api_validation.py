"""Additional API validation and error-path coverage."""

from __future__ import annotations


def test_pagination_rejects_non_integers_and_bounds(client) -> None:  # type: ignore[no-untyped-def]
    bad_int = client.get("/api/v1/services?page=abc")
    assert bad_int.status_code == 400
    too_big = client.get("/api/v1/builds?per_page=101")
    assert too_big.status_code == 400
    deploy_page = client.get("/api/v1/deployments?page=nope")
    assert deploy_page.status_code == 400


def test_json_array_body_rejected(client) -> None:  # type: ignore[no-untyped-def]
    response = client.post(
        "/api/v1/services",
        data="[]",
        content_type="application/json",
    )
    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "bad_request"


def test_service_filter_and_create_validation(client) -> None:  # type: ignore[no-untyped-def]
    bad_filter = client.get("/api/v1/services?status=unknown")
    assert bad_filter.status_code == 400

    bad_slug = client.post(
        "/api/v1/services",
        json={"name": "Bad Slug", "slug": "Not Valid", "status": "operational"},
    )
    assert bad_slug.status_code == 400

    bad_status = client.post(
        "/api/v1/services",
        json={"name": "X", "slug": "x-service", "status": "broken"},
    )
    assert bad_status.status_code == 400


def test_build_filters_and_create_validation(client) -> None:  # type: ignore[no-untyped-def]
    listed = client.get("/api/v1/builds?service_id=1&branch=main")
    assert listed.status_code == 200
    assert listed.get_json()["pagination"]["total"] >= 1

    missing_service = client.post(
        "/api/v1/builds",
        json={"commit_sha": "abcdef1", "branch": "main"},
    )
    assert missing_service.status_code == 400

    bad_status = client.post(
        "/api/v1/builds",
        json={
            "service_id": 1,
            "commit_sha": "abcdef1",
            "branch": "main",
            "status": "mystery",
        },
    )
    assert bad_status.status_code == 400

    missing_sha = client.post(
        "/api/v1/builds",
        json={"service_id": 1, "branch": "main"},
    )
    assert missing_sha.status_code == 400

    unknown_service = client.post(
        "/api/v1/builds",
        json={"service_id": 999, "commit_sha": "abcdef1", "branch": "main"},
    )
    assert unknown_service.status_code == 404


def test_deployment_filters_and_create_validation(client) -> None:  # type: ignore[no-untyped-def]
    listed = client.get("/api/v1/deployments?status=success&service_id=1")
    assert listed.status_code == 200

    bad_status = client.get("/api/v1/deployments?status=mystery")
    assert bad_status.status_code == 400
    bad_service = client.get("/api/v1/deployments?service_id=abc")
    assert bad_service.status_code == 400

    missing_service = client.post(
        "/api/v1/deployments",
        json={"environment": "staging", "version": "1.0.0"},
    )
    assert missing_service.status_code == 400

    bad_build = client.post(
        "/api/v1/deployments",
        json={
            "service_id": 1,
            "build_id": "nope",
            "environment": "staging",
            "version": "1.0.0",
        },
    )
    assert bad_build.status_code == 400

    bad_status_create = client.post(
        "/api/v1/deployments",
        json={
            "service_id": 1,
            "environment": "staging",
            "status": "mystery",
            "version": "1.0.0",
        },
    )
    assert bad_status_create.status_code == 400

    missing_version = client.post(
        "/api/v1/deployments",
        json={"service_id": 1, "environment": "staging"},
    )
    assert missing_version.status_code == 400

    unknown_build = client.post(
        "/api/v1/deployments",
        json={
            "service_id": 1,
            "build_id": 999,
            "environment": "staging",
            "version": "1.0.0",
        },
    )
    assert unknown_build.status_code == 404

    mismatch = client.post(
        "/api/v1/deployments",
        json={
            "service_id": 2,
            "build_id": 1,
            "environment": "staging",
            "version": "1.0.0",
        },
    )
    assert mismatch.status_code == 400


def test_html_and_json_error_pages(client) -> None:  # type: ignore[no-untyped-def]
    html = client.get("/invalid-route", headers={"Accept": "text/html"})
    assert html.status_code == 404
    assert b"404" in html.data

    json_pref = client.get("/invalid-route", headers={"Accept": "application/json"})
    assert json_pref.status_code == 404
    assert json_pref.get_json()["error"]["code"] == "not_found"
