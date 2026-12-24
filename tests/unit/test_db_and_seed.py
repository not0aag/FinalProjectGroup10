"""Unit tests for database helpers and demo seeding."""

from __future__ import annotations

from pipeline_board.db import connect, fetch_one, init_db
from pipeline_board.seed import seed_if_empty


def test_init_and_seed(tmp_path) -> None:  # type: ignore[no-untyped-def]
    path = str(tmp_path / "board.db")
    init_db(path)
    assert seed_if_empty(path) is True
    assert seed_if_empty(path) is False
    connection = connect(path)
    try:
        services = fetch_one(connection, "SELECT COUNT(*) AS count FROM services")
        builds = fetch_one(connection, "SELECT COUNT(*) AS count FROM builds")
        deployments = fetch_one(connection, "SELECT COUNT(*) AS count FROM deployments")
        assert services is not None and int(services["count"]) == 4
        assert builds is not None and int(builds["count"]) == 8
        assert deployments is not None and int(deployments["count"]) == 6
    finally:
        connection.close()
