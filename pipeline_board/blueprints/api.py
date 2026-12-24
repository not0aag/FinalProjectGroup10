"""Versioned REST API for services, builds, and deployments."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

from flask import Blueprint, jsonify, request
from werkzeug.exceptions import BadRequest, Conflict, NotFound

from pipeline_board.db import execute, fetch_all, fetch_one, get_db, transaction
from pipeline_board.errors import error_body

bp = Blueprint("api_v1", __name__, url_prefix="/api/v1")

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")
SERVICE_STATUSES = {"operational", "degraded", "down"}
BUILD_STATUSES = {"queued", "running", "success", "failed"}
DEPLOY_STATUSES = {"pending", "success", "failed", "rolled_back"}
ENVIRONMENTS = {"staging", "production"}


def _now() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def _json_error(code: str, message: str, status: int, details: list[dict[str, str]] | None = None):  # type: ignore[no-untyped-def]
    response = jsonify(error_body(code, message, details))
    response.status_code = status
    return response


def _parse_pagination() -> tuple[int, int] | Any:
    try:
        page = int(request.args.get("page", "1"))
        per_page = int(request.args.get("per_page", "20"))
    except ValueError:
        return _json_error(
            "validation_error",
            "page and per_page must be integers",
            400,
            [
                {"field": "page", "message": "must be an integer"},
                {"field": "per_page", "message": "must be an integer"},
            ],
        )
    details: list[dict[str, str]] = []
    if page < 1:
        details.append({"field": "page", "message": "must be >= 1"})
    if per_page < 1 or per_page > 100:
        details.append({"field": "per_page", "message": "must be between 1 and 100"})
    if details:
        return _json_error("validation_error", "Invalid pagination parameters", 400, details)
    return page, per_page


def _paginate(total: int, page: int, per_page: int) -> dict[str, int]:
    pages = (total + per_page - 1) // per_page if total else 0
    return {"page": page, "per_page": per_page, "total": total, "pages": pages}


def _require_json() -> dict[str, Any] | Any:
    if not request.is_json:
        return _json_error("unsupported_media_type", "Content-Type must be application/json", 415)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _json_error("bad_request", "JSON object body is required", 400)
    return payload


def _service_or_404(service_id: int) -> dict[str, Any]:
    service = fetch_one(get_db(), "SELECT * FROM services WHERE id = ?", (service_id,))
    if service is None:
        raise NotFound(f"Service {service_id} was not found")
    return service


@bp.get("/summary")
def summary():  # type: ignore[no-untyped-def]
    db = get_db()
    services = fetch_all(db, "SELECT status, COUNT(*) AS count FROM services GROUP BY status")
    builds = fetch_all(db, "SELECT status, COUNT(*) AS count FROM builds GROUP BY status")
    deployments = fetch_all(
        db,
        """
        SELECT environment, status, COUNT(*) AS count
        FROM deployments
        GROUP BY environment, status
        """,
    )
    service_counts = {row["status"]: int(row["count"]) for row in services}
    build_counts = {row["status"]: int(row["count"]) for row in builds}
    deploy_counts: dict[str, dict[str, int]] = {"staging": {}, "production": {}}
    for row in deployments:
        env = str(row["environment"])
        deploy_counts.setdefault(env, {})[str(row["status"])] = int(row["count"])
    return jsonify(
        {
            "services": {
                "total": sum(service_counts.values()),
                "by_status": service_counts,
            },
            "builds": {"total": sum(build_counts.values()), "by_status": build_counts},
            "deployments": deploy_counts,
        }
    )


@bp.get("/services")
def list_services():  # type: ignore[no-untyped-def]
    parsed = _parse_pagination()
    if not isinstance(parsed, tuple):
        return parsed
    page, per_page = parsed
    clauses: list[str] = []
    params: list[Any] = []
    status = request.args.get("status")
    query = request.args.get("q")
    if status:
        if status not in SERVICE_STATUSES:
            return _json_error(
                "validation_error",
                "Invalid status filter",
                400,
                [{"field": "status", "message": "must be operational, degraded, or down"}],
            )
        clauses.append("status = ?")
        params.append(status)
    if query:
        clauses.append("(name LIKE ? OR slug LIKE ? OR description LIKE ?)")
        like = f"%{query}%"
        params.extend([like, like, like])
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    db = get_db()
    count_row = fetch_one(db, f"SELECT COUNT(*) AS count FROM services {where}", params)
    total = int(count_row["count"]) if count_row else 0
    offset = (page - 1) * per_page
    rows = fetch_all(
        db,
        f"SELECT * FROM services {where} ORDER BY id ASC LIMIT ? OFFSET ?",
        [*params, per_page, offset],
    )
    return jsonify({"data": rows, "pagination": _paginate(total, page, per_page)})


@bp.get("/services/<int:service_id>")
def get_service(service_id: int):  # type: ignore[no-untyped-def]
    return jsonify(_service_or_404(service_id))


@bp.post("/services")
def create_service():  # type: ignore[no-untyped-def]
    payload = _require_json()
    if not isinstance(payload, dict):
        return payload
    details: list[dict[str, str]] = []
    name = str(payload.get("name") or "").strip()
    slug = str(payload.get("slug") or "").strip()
    description = str(payload.get("description") or "").strip()
    owner = str(payload.get("owner") or "group-10").strip() or "group-10"
    status = str(payload.get("status") or "operational").strip()
    if not name:
        details.append({"field": "name", "message": "is required"})
    if not slug:
        details.append({"field": "slug", "message": "is required"})
    elif not SLUG_RE.match(slug):
        details.append({"field": "slug", "message": "must be lowercase kebab-case"})
    if status not in SERVICE_STATUSES:
        details.append({"field": "status", "message": "must be operational, degraded, or down"})
    if details:
        return _json_error("validation_error", "Request validation failed", 400, details)

    db = get_db()
    existing = fetch_one(db, "SELECT id FROM services WHERE slug = ?", (slug,))
    if existing:
        raise Conflict(f"Service slug {slug!r} already exists")
    with transaction(db):
        cursor = execute(
            db,
            """
            INSERT INTO services (name, slug, description, owner, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (name, slug, description, owner, status, _now()),
        )
        service_id = int(cursor.lastrowid or 0)
    created = fetch_one(db, "SELECT * FROM services WHERE id = ?", (service_id,))
    response = jsonify(created)
    response.status_code = 201
    response.headers["Location"] = f"/api/v1/services/{service_id}"
    return response


@bp.get("/builds")
def list_builds():  # type: ignore[no-untyped-def]
    parsed = _parse_pagination()
    if not isinstance(parsed, tuple):
        return parsed
    page, per_page = parsed
    clauses: list[str] = []
    params: list[Any] = []
    status = request.args.get("status")
    branch = request.args.get("branch")
    service_id = request.args.get("service_id")
    if status:
        if status not in BUILD_STATUSES:
            return _json_error(
                "validation_error",
                "Invalid status filter",
                400,
                [{"field": "status", "message": "must be queued, running, success, or failed"}],
            )
        clauses.append("status = ?")
        params.append(status)
    if branch:
        clauses.append("branch = ?")
        params.append(branch)
    if service_id:
        try:
            params.append(int(service_id))
        except ValueError:
            return _json_error(
                "validation_error",
                "service_id must be an integer",
                400,
                [{"field": "service_id", "message": "must be an integer"}],
            )
        clauses.append("service_id = ?")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    db = get_db()
    count_row = fetch_one(db, f"SELECT COUNT(*) AS count FROM builds {where}", params)
    total = int(count_row["count"]) if count_row else 0
    offset = (page - 1) * per_page
    rows = fetch_all(
        db,
        f"SELECT * FROM builds {where} ORDER BY id DESC LIMIT ? OFFSET ?",
        [*params, per_page, offset],
    )
    return jsonify({"data": rows, "pagination": _paginate(total, page, per_page)})


@bp.get("/builds/<int:build_id>")
def get_build(build_id: int):  # type: ignore[no-untyped-def]
    build = fetch_one(get_db(), "SELECT * FROM builds WHERE id = ?", (build_id,))
    if build is None:
        raise NotFound(f"Build {build_id} was not found")
    return jsonify(build)


@bp.post("/builds")
def create_build():  # type: ignore[no-untyped-def]
    payload = _require_json()
    if not isinstance(payload, dict):
        return payload
    details: list[dict[str, str]] = []
    raw_service_id = payload.get("service_id")
    try:
        if raw_service_id is None:
            raise TypeError
        service_id = int(raw_service_id)
    except (TypeError, ValueError):
        service_id = 0
        details.append({"field": "service_id", "message": "must be an integer"})
    commit_sha = str(payload.get("commit_sha") or "").strip()
    branch = str(payload.get("branch") or "").strip()
    status = str(payload.get("status") or "queued").strip()
    triggered_by = str(payload.get("triggered_by") or "api").strip() or "api"
    if not commit_sha:
        details.append({"field": "commit_sha", "message": "is required"})
    elif not SHA_RE.match(commit_sha):
        details.append({"field": "commit_sha", "message": "must be a 7-40 character hex SHA"})
    if not branch:
        details.append({"field": "branch", "message": "is required"})
    if status not in BUILD_STATUSES:
        details.append(
            {"field": "status", "message": "must be queued, running, success, or failed"}
        )
    if details:
        return _json_error("validation_error", "Request validation failed", 400, details)

    db = get_db()
    _service_or_404(service_id)
    started = _now()
    finished = started if status in {"success", "failed"} else None
    with transaction(db):
        cursor = execute(
            db,
            """
            INSERT INTO builds (
                service_id, commit_sha, branch, status, started_at, finished_at,
                duration_ms, triggered_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (service_id, commit_sha.lower(), branch, status, started, finished, None, triggered_by),
        )
        build_id = int(cursor.lastrowid or 0)
    created = fetch_one(db, "SELECT * FROM builds WHERE id = ?", (build_id,))
    response = jsonify(created)
    response.status_code = 201
    response.headers["Location"] = f"/api/v1/builds/{build_id}"
    return response


@bp.get("/deployments")
def list_deployments():  # type: ignore[no-untyped-def]
    parsed = _parse_pagination()
    if not isinstance(parsed, tuple):
        return parsed
    page, per_page = parsed
    clauses: list[str] = []
    params: list[Any] = []
    environment = request.args.get("environment")
    status = request.args.get("status")
    service_id = request.args.get("service_id")
    if environment:
        if environment not in ENVIRONMENTS:
            return _json_error(
                "validation_error",
                "Invalid environment filter",
                400,
                [{"field": "environment", "message": "must be staging or production"}],
            )
        clauses.append("environment = ?")
        params.append(environment)
    if status:
        if status not in DEPLOY_STATUSES:
            return _json_error(
                "validation_error",
                "Invalid status filter",
                400,
                [
                    {
                        "field": "status",
                        "message": "must be pending, success, failed, or rolled_back",
                    }
                ],
            )
        clauses.append("status = ?")
        params.append(status)
    if service_id:
        try:
            params.append(int(service_id))
        except ValueError:
            return _json_error(
                "validation_error",
                "service_id must be an integer",
                400,
                [{"field": "service_id", "message": "must be an integer"}],
            )
        clauses.append("service_id = ?")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    db = get_db()
    count_row = fetch_one(db, f"SELECT COUNT(*) AS count FROM deployments {where}", params)
    total = int(count_row["count"]) if count_row else 0
    offset = (page - 1) * per_page
    rows = fetch_all(
        db,
        f"SELECT * FROM deployments {where} ORDER BY id DESC LIMIT ? OFFSET ?",
        [*params, per_page, offset],
    )
    return jsonify({"data": rows, "pagination": _paginate(total, page, per_page)})


@bp.get("/deployments/<int:deployment_id>")
def get_deployment(deployment_id: int):  # type: ignore[no-untyped-def]
    deployment = fetch_one(get_db(), "SELECT * FROM deployments WHERE id = ?", (deployment_id,))
    if deployment is None:
        raise NotFound(f"Deployment {deployment_id} was not found")
    return jsonify(deployment)


@bp.post("/deployments")
def create_deployment():  # type: ignore[no-untyped-def]
    payload = _require_json()
    if not isinstance(payload, dict):
        return payload
    details: list[dict[str, str]] = []
    raw_service_id = payload.get("service_id")
    try:
        if raw_service_id is None:
            raise TypeError
        service_id = int(raw_service_id)
    except (TypeError, ValueError):
        service_id = 0
        details.append({"field": "service_id", "message": "must be an integer"})
    build_id_raw = payload.get("build_id")
    build_id: int | None
    if build_id_raw in (None, ""):
        build_id = None
    else:
        try:
            build_id = int(build_id_raw)
        except (TypeError, ValueError):
            build_id = None
            details.append({"field": "build_id", "message": "must be an integer"})
    environment = str(payload.get("environment") or "").strip()
    status = str(payload.get("status") or "pending").strip()
    version = str(payload.get("version") or "").strip()
    deployed_by = str(payload.get("deployed_by") or "api").strip() or "api"
    if environment not in ENVIRONMENTS:
        details.append({"field": "environment", "message": "must be staging or production"})
    if status not in DEPLOY_STATUSES:
        details.append(
            {"field": "status", "message": "must be pending, success, failed, or rolled_back"}
        )
    if not version:
        details.append({"field": "version", "message": "is required"})
    if details:
        return _json_error("validation_error", "Request validation failed", 400, details)

    db = get_db()
    _service_or_404(service_id)
    if build_id is not None:
        build = fetch_one(db, "SELECT id, service_id FROM builds WHERE id = ?", (build_id,))
        if build is None:
            raise NotFound(f"Build {build_id} was not found")
        if int(build["service_id"]) != service_id:
            raise BadRequest("build_id does not belong to the given service_id")
    with transaction(db):
        cursor = execute(
            db,
            """
            INSERT INTO deployments (
                service_id, build_id, environment, status, version, deployed_at, deployed_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (service_id, build_id, environment, status, version, _now(), deployed_by),
        )
        deployment_id = int(cursor.lastrowid or 0)
    created = fetch_one(db, "SELECT * FROM deployments WHERE id = ?", (deployment_id,))
    response = jsonify(created)
    response.status_code = 201
    response.headers["Location"] = f"/api/v1/deployments/{deployment_id}"
    return response
