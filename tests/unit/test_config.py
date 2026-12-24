"""Unit tests for typed settings parsing."""

from __future__ import annotations

import pytest
from pipeline_board.config import ConfigError, Settings


def test_defaults(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    for key in (
        "APP_ENV",
        "PORT",
        "LOG_LEVEL",
        "APP_VERSION",
        "GIT_SHA",
        "BUILD_TIME",
        "DATABASE_PATH",
        "SECRET_KEY",
        "GUNICORN_WORKERS",
        "SEED_DEMO_DATA",
    ):
        monkeypatch.delenv(key, raising=False)
    settings = Settings.from_env(database_path=str(tmp_path / "db.sqlite"))
    assert settings.app_env == "development"
    assert settings.port == 8000
    assert settings.log_level == "INFO"
    assert settings.seed_demo_data is True


def test_custom_values(monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:  # type: ignore[no-untyped-def]
    monkeypatch.setenv("APP_ENV", "staging")
    monkeypatch.setenv("PORT", "5000")
    monkeypatch.setenv("LOG_LEVEL", "debug")
    monkeypatch.setenv("APP_VERSION", "9.9.9")
    monkeypatch.setenv("GIT_SHA", "abc1234")
    monkeypatch.setenv("GUNICORN_WORKERS", "3")
    monkeypatch.setenv("SEED_DEMO_DATA", "false")
    settings = Settings.from_env(database_path=str(tmp_path / "db.sqlite"))
    assert settings.app_env == "staging"
    assert settings.port == 5000
    assert settings.log_level == "DEBUG"
    assert settings.app_version == "9.9.9"
    assert settings.git_sha == "abc1234"
    assert settings.gunicorn_workers == 3
    assert settings.seed_demo_data is False


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("APP_ENV", "qa"),
        ("PORT", "nope"),
        ("PORT", "0"),
        ("PORT", "70000"),
        ("LOG_LEVEL", "TRACE"),
        ("GUNICORN_WORKERS", "0"),
        ("GUNICORN_WORKERS", "x"),
        ("SEED_DEMO_DATA", "maybe"),
    ],
)
def test_invalid_values(monkeypatch: pytest.MonkeyPatch, name: str, value: str) -> None:
    monkeypatch.setenv(name, value)
    with pytest.raises(ConfigError):
        Settings.from_env()
