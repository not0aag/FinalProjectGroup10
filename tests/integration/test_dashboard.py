"""Integration tests for the dashboard and docs pages."""

from __future__ import annotations


def test_dashboard_renders(client) -> None:  # type: ignore[no-untyped-def]
    response = client.get("/")
    assert response.status_code == 200
    assert b"Pipeline Status Board" in response.data
    assert b"Hello from CI/CD Project" in response.data
    assert b"/api/docs" in response.data


def test_dashboard_alias(client) -> None:  # type: ignore[no-untyped-def]
    response = client.get("/dashboard")
    assert response.status_code == 200
    assert b"Pipeline Status Board" in response.data


def test_api_docs_render_swagger(client) -> None:  # type: ignore[no-untyped-def]
    response = client.get("/api/docs")
    assert response.status_code == 200
    assert b"swagger-ui" in response.data
    assert b"/api/openapi.json" in response.data


def test_static_assets(client) -> None:  # type: ignore[no-untyped-def]
    css = client.get("/static/css/app.css")
    js = client.get("/static/js/dashboard.js")
    swagger = client.get("/static/vendor/swagger-ui/swagger-ui.css")
    favicon = client.get("/favicon.ico")
    assert css.status_code == 200
    assert js.status_code == 200
    assert swagger.status_code == 200
    assert favicon.status_code in {301, 302}
