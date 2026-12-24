"""Typed application settings loaded from the environment."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

VALID_ENVS = ("development", "staging", "production", "testing")
VALID_LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


class ConfigError(ValueError):
    """Raised when environment configuration is invalid."""


def _env(name: str, default: str) -> str:
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    return value.strip()


def _parse_port(raw: str) -> int:
    try:
        port = int(raw)
    except ValueError as exc:
        raise ConfigError(f"PORT must be an integer, got {raw!r}") from exc
    if not 1 <= port <= 65535:
        raise ConfigError(f"PORT must be between 1 and 65535, got {port}")
    return port


def _parse_workers(raw: str) -> int:
    try:
        workers = int(raw)
    except ValueError as exc:
        raise ConfigError(f"GUNICORN_WORKERS must be an integer, got {raw!r}") from exc
    if workers < 1:
        raise ConfigError("GUNICORN_WORKERS must be at least 1")
    return workers


@dataclass(frozen=True)
class Settings:
    """Runtime configuration for the Pipeline Status Board."""

    app_env: str
    port: int
    log_level: str
    app_version: str
    git_sha: str
    build_time: str
    database_path: str
    secret_key: str
    gunicorn_workers: int
    seed_demo_data: bool

    @classmethod
    def from_env(cls, *, database_path: str | None = None) -> Settings:
        app_env = _env("APP_ENV", "development").lower()
        if app_env not in VALID_ENVS:
            raise ConfigError(f"APP_ENV must be one of {', '.join(VALID_ENVS)}, got {app_env!r}")

        log_level = _env("LOG_LEVEL", "INFO").upper()
        if log_level not in VALID_LOG_LEVELS:
            raise ConfigError(
                f"LOG_LEVEL must be one of {', '.join(VALID_LOG_LEVELS)}, got {log_level!r}"
            )

        default_db = str(Path("instance") / "pipeline_board.db")
        seed_flag = _env("SEED_DEMO_DATA", "true").lower()
        if seed_flag not in {"true", "false", "1", "0", "yes", "no"}:
            raise ConfigError("SEED_DEMO_DATA must be a boolean-like value")

        return cls(
            app_env=app_env,
            port=_parse_port(_env("PORT", "8000")),
            log_level=log_level,
            app_version=_env("APP_VERSION", "2.0.0"),
            git_sha=_env("GIT_SHA", "unknown"),
            build_time=_env("BUILD_TIME", "unknown"),
            database_path=database_path or _env("DATABASE_PATH", default_db),
            secret_key=_env("SECRET_KEY", "dev-only-change-me"),
            gunicorn_workers=_parse_workers(_env("GUNICORN_WORKERS", "2")),
            seed_demo_data=seed_flag in {"true", "1", "yes"},
        )
