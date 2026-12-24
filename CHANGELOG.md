# Changelog

## 2.0.0 — 2026-12-24

### Added

- Pipeline Status Board dashboard, versioned REST API, OpenAPI/Swagger docs
- Liveness and readiness probes, Prometheus metrics, structured JSON logs
- SQLite persistence with seeded demo services, builds, and deployments
- Multi-stage non-root Docker image served by gunicorn
- Multi-version CI with ruff, mypy, coverage, container smoke tests, Trivy, and SBOM
- GHCR publish configuration, Dependabot, release workflow, and project governance docs

### Changed

- Runtime upgraded from Python 3.8 to Python 3.12 in Docker and 3.11–3.13 in CI
- Staging host port remains 5000; production host port is consistently 8000
- Smoke, functional, and performance tests now run in CI instead of being skipped

### Fixed

- README production port mismatch (6000 vs 8000)
- Root-level screenshot clutter, moved to `docs/screenshots/`
- Flask development server in the container
