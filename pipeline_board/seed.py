"""Seed the SQLite database with demo pipeline data."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from pipeline_board.db import connect, fetch_one

SERVICES = (
    {
        "name": "Pipeline Status Board",
        "slug": "pipeline-board",
        "description": "Showcase dashboard and API for Group 10 CI/CD.",
        "owner": "group-10",
        "status": "operational",
    },
    {
        "name": "Checkout API",
        "slug": "checkout-api",
        "description": "Public checkout service used in the demo catalog.",
        "owner": "platform",
        "status": "operational",
    },
    {
        "name": "Payments Worker",
        "slug": "payments-worker",
        "description": "Async settlement worker with a recent failed deploy.",
        "owner": "payments",
        "status": "degraded",
    },
    {
        "name": "Docs Site",
        "slug": "docs-site",
        "description": "Static documentation published from main.",
        "owner": "docs",
        "status": "operational",
    },
)


def _iso(moment: datetime) -> str:
    return moment.replace(microsecond=0).isoformat()


def seed_if_empty(database_path: str) -> bool:
    """Insert demo rows when the services table is empty. Returns True if seeded."""
    connection = connect(database_path)
    try:
        existing = fetch_one(connection, "SELECT COUNT(*) AS count FROM services")
        if existing and int(existing["count"]) > 0:
            return False

        now = datetime.now(UTC)
        service_ids: dict[str, int] = {}
        for index, service in enumerate(SERVICES):
            created = now - timedelta(days=21 - index)
            cursor = connection.execute(
                """
                INSERT INTO services (name, slug, description, owner, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    service["name"],
                    service["slug"],
                    service["description"],
                    service["owner"],
                    service["status"],
                    _iso(created),
                ),
            )
            service_ids[service["slug"]] = int(cursor.lastrowid or 0)

        build_specs = (
            ("pipeline-board", "a1b2c3d4e5f6", "main", "success", 18, 142_000, "2.0.0"),
            ("pipeline-board", "9f8e7d6c5b4a", "staging", "success", 8, 128_000, "2.0.0-rc.1"),
            ("checkout-api", "112233445566", "main", "success", 16, 201_000, "1.8.4"),
            ("checkout-api", "77889900aabb", "feature/cart", "failed", 4, 64_000, "1.8.5-dev"),
            ("payments-worker", "abcabcabcabc", "main", "success", 12, 176_000, "3.2.1"),
            ("payments-worker", "ddddeeeeffff", "staging", "failed", 2, 91_000, "3.3.0-rc.2"),
            ("docs-site", "0f0f0f0f0f0f", "main", "success", 20, 54_000, "4.1.0"),
            ("docs-site", "1a1a1a1a1a1a", "staging", "running", 0, None, "4.2.0-rc.1"),
        )

        build_ids: list[tuple[int, str, str, str]] = []
        for slug, sha, branch, status, hours_ago, duration, version in build_specs:
            started = now - timedelta(hours=hours_ago, minutes=12)
            finished = (
                None if status == "running" else started + timedelta(milliseconds=duration or 0)
            )
            cursor = connection.execute(
                """
                INSERT INTO builds (
                    service_id, commit_sha, branch, status, started_at, finished_at,
                    duration_ms, triggered_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    service_ids[slug],
                    sha,
                    branch,
                    status,
                    _iso(started),
                    _iso(finished) if finished else None,
                    duration,
                    "github-actions",
                ),
            )
            build_ids.append((int(cursor.lastrowid or 0), slug, status, version))

        deployments = (
            (0, "production", "success", 17),
            (1, "staging", "success", 7),
            (2, "production", "success", 15),
            (4, "production", "success", 11),
            (5, "staging", "failed", 2),
            (6, "production", "success", 19),
        )
        for build_index, environment, status, hours_ago in deployments:
            build_id, slug, _build_status, version = build_ids[build_index]
            connection.execute(
                """
                INSERT INTO deployments (
                    service_id, build_id, environment, status, version, deployed_at, deployed_by
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    service_ids[slug],
                    build_id,
                    environment,
                    status,
                    version,
                    _iso(now - timedelta(hours=hours_ago)),
                    "github-actions",
                ),
            )

        connection.commit()
        return True
    finally:
        connection.close()
