# Pipeline Status Board

Showcase Flask service for **Group 10 · Software Process Management · Part A (DevOps & Infrastructure)**.

The original course project was a two-route Flask app. This repository keeps that teaching purpose — feature branches, staging, production, Docker, and GitHub Actions — and grows it into a demo-ready status board with a versioned API, health probes, metrics, and a CI pipeline that actually builds and tests the container.

[![CI Pipeline](https://github.com/not0aag/FinalProjectGroup10/actions/workflows/ci.yml/badge.svg)](https://github.com/not0aag/FinalProjectGroup10/actions/workflows/ci.yml)
[![Deploy to Staging](https://github.com/not0aag/FinalProjectGroup10/actions/workflows/staging.yml/badge.svg)](https://github.com/not0aag/FinalProjectGroup10/actions/workflows/staging.yml)
[![Deploy to Production](https://github.com/not0aag/FinalProjectGroup10/actions/workflows/production.yml/badge.svg)](https://github.com/not0aag/FinalProjectGroup10/actions/workflows/production.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

## What this demonstrates

- Application factory, blueprints, and typed environment config
- Versioned REST API (`/api/v1`) with validation, pagination, and consistent JSON errors
- OpenAPI 3 spec at `/api/openapi.json` and Swagger UI at `/api/docs`
- Server-rendered dashboard with seeded SQLite demo data (no external services or API keys)
- Liveness/readiness probes, structured JSON logs, request IDs, and Prometheus metrics
- Multi-stage, non-root Docker image served by gunicorn
- Multi-version Python CI with ruff, mypy, pytest coverage, container smoke tests, Trivy, and SBOM generation

## Architecture and delivery flow

```mermaid
flowchart LR
  feature["feature/*"] --> stagingBranch["staging"]
  stagingBranch --> mainBranch["main"]
  feature --> ci["CI: lint, types, tests"]
  stagingBranch --> stagingWf["Staging workflow"]
  mainBranch --> prodWf["Production workflow"]
  stagingWf --> ghcr["GHCR image"]
  prodWf --> ghcr
  ghcr --> stagingEnv["Staging :5000"]
  ghcr --> prodEnv["Production :8000"]
```

Runtime layout:

```text
Browser / probes / Prometheus
        │
        ▼
 gunicorn  →  Flask factory
                ├── dashboard (/)
                ├── health (/health, /health/live, /health/ready)
                ├── metrics (/metrics)
                └── API v1 + OpenAPI (/api/v1, /api/docs)
                        │
                        ▼
                   SQLite (seeded demo data)
```

## Quick start

### Prerequisites

- Python 3.11, 3.12, or 3.13
- Docker Engine and Docker Compose v2
- Git

### Local development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
python app.py
```

Open:

- Dashboard: http://localhost:8000/
- Health: http://localhost:8000/health
- API docs: http://localhost:8000/api/docs
- Metrics: http://localhost:8000/metrics

gunicorn is the production server:

```bash
gunicorn -c gunicorn.conf.py wsgi:app
```

### Quality checks

```bash
ruff check .
ruff format --check .
mypy pipeline_board app.py wsgi.py gunicorn.conf.py
pytest --cov=pipeline_board --cov-report=term-missing --cov-fail-under=90
```

## Docker

### Single container

```bash
docker build -t pipeline-status-board:local \
  --build-arg APP_VERSION=2.0.0 \
  --build-arg GIT_SHA="$(git rev-parse --short HEAD)" \
  --build-arg BUILD_TIME="$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
  .
docker run --rm -p 8000:8000 -e APP_ENV=development pipeline-status-board:local
```

The image runs as UID 10001, listens on container port **8000**, and uses a Python readiness probe. No `curl` or root process is required.

### Compose environments

```bash
docker compose up --build staging
docker compose up --build production
docker compose up --build
docker compose --profile monitoring up --build
docker compose down
```

| Environment | Host port | Container port | Health URL |
| ----------- | --------- | -------------- | ---------- |
| Local / gunicorn | 8000 | 8000 | http://localhost:8000/health |
| Staging | 5000 | 8000 | http://localhost:5000/health |
| Production | 8000 | 8000 | http://localhost:8000/health |
| Prometheus (optional profile) | 9090 | 9090 | http://localhost:9090 |

The historical course screenshots in [`docs/screenshots/`](docs/screenshots/) still show the original 5000/6000 mapping. Current Compose, workflows, and this README all use **staging 5000** and **production 8000**.

## API

Interactive docs: [`/api/docs`](http://localhost:8000/api/docs)

| Method | Path | Purpose |
| ------ | ---- | ------- |
| `GET` | `/` | Dashboard (still contains `Hello from CI/CD Project`) |
| `GET` | `/health` | `{status, env, version, commit, build_time, uptime_seconds}` |
| `GET` | `/health/live` | Liveness |
| `GET` | `/health/ready` | Readiness, including SQLite |
| `GET` | `/metrics` | Prometheus text format |
| `GET` | `/api/openapi.json` | OpenAPI 3 document |
| `GET/POST` | `/api/v1/services` | List or create services |
| `GET` | `/api/v1/services/{id}` | Fetch one service |
| `GET/POST` | `/api/v1/builds` | List or create builds |
| `GET` | `/api/v1/builds/{id}` | Fetch one build |
| `GET/POST` | `/api/v1/deployments` | List or create deployments |
| `GET` | `/api/v1/deployments/{id}` | Fetch one deployment |
| `GET` | `/api/v1/summary` | Dashboard aggregates |

List endpoints accept `page`, `per_page`, and resource-specific filters (`status`, `q`, `environment`, `service_id`, `branch`).

Example:

```bash
curl -s http://localhost:8000/api/v1/deployments?environment=production | python -m json.tool
curl -s -X POST http://localhost:8000/api/v1/services \
  -H 'Content-Type: application/json' \
  -d '{"name":"Search API","slug":"search-api","status":"operational"}'
```

Errors use one JSON shape:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Request validation failed",
    "details": [{ "field": "slug", "message": "is required" }]
  }
}
```

## Configuration

| Variable | Default | Purpose |
| -------- | ------- | ------- |
| `APP_ENV` | `development` | `development`, `staging`, `production`, or `testing` |
| `PORT` | `8000` | Bind port for local runs, gunicorn, and the container |
| `LOG_LEVEL` | `INFO` | Python log level |
| `APP_VERSION` | `2.0.0` | Reported by `/health` and the dashboard |
| `GIT_SHA` | `unknown` | Commit SHA baked in at image build time |
| `BUILD_TIME` | `unknown` | Image build timestamp |
| `DATABASE_PATH` | `instance/pipeline_board.db` | SQLite file |
| `SEED_DEMO_DATA` | `true` | Insert demo services, builds, and deployments |
| `GUNICORN_WORKERS` | `2` | gunicorn worker processes |
| `BASE_URL` | unset | When set, e2e tests hit this live URL instead of starting a local server |

## CI/CD

| Workflow | Trigger | What it does |
| -------- | ------- | ------------ |
| [`ci.yml`](.github/workflows/ci.yml) | Push/PR to `main` or `staging` | ruff, mypy, pytest + coverage on Python 3.11/3.12/3.13; build the image; wait for `/health/ready`; run e2e tests; Trivy scan; SBOM |
| [`staging.yml`](.github/workflows/staging.yml) | Push to `staging` | Build, run on host port 5000, verify `APP_ENV=staging`, publish `ghcr.io/not0aag/finalprojectgroup10:staging` when package permissions allow |
| [`production.yml`](.github/workflows/production.yml) | Push to `main`, tags, or manual dispatch | Build, run on host port 8000, verify production health, publish multi-arch GHCR tags |
| [`release.yml`](.github/workflows/release.yml) | Tags `v*` | Create a GitHub Release from `CHANGELOG.md` |

Image publishing uses `GITHUB_TOKEN` with `packages: write`. The first publish may require the repository owner to enable GitHub Packages for this repo. Verification still runs if the push is rejected.

Dependabot watches pip, Docker, and GitHub Actions.

## Branching strategy

```text
main            → Production
  ↑
staging         → Staging verification
  ↑
feature/*       → Feature development
```

1. Branch from `staging` or `main`: `git checkout -b feature/my-change`
2. Open a pull request and wait for CI
3. Merge to `staging` for the staging workflow
4. Merge `staging` to `main` for production verification and image publish

## Project structure

```text
.
├── app.py                      # Compatibility entrypoint (`from app import app`)
├── wsgi.py                     # gunicorn entrypoint
├── gunicorn.conf.py
├── pipeline_board/             # Application factory, API, dashboard, metrics
├── tests/
│   ├── test_app.py             # Original five unit tests
│   ├── unit/
│   ├── integration/
│   └── e2e/                    # Smoke, functional, and performance tests
├── Dockerfile
├── docker-compose.yml
├── .github/workflows/
└── docs/screenshots/           # Original course evidence
```

## Troubleshooting

**Port already in use**

```bash
docker compose down
ss -ltnp | grep -E '5000|8000'
```

**Readiness never becomes healthy**

```bash
docker compose logs staging production
python scripts/wait_for_health.py --url http://127.0.0.1:8000/health/ready
```

**Import errors**

Run commands from the repository root and reinstall:

```bash
pip install -r requirements.txt -r requirements-dev.txt
```

## Course requirements

- [x] Flask API with multiple endpoints
- [x] Docker containerization
- [x] Docker Compose for staging and production
- [x] GitHub Actions CI, staging, and production workflows
- [x] Automated pytest suite, including container tests in CI
- [x] Health checks
- [x] Environment-based configuration
- [x] Documented ports: staging 5000, production 8000
- [x] README and branching strategy

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Security reports belong in [SECURITY.md](SECURITY.md).

## License

MIT. See [LICENSE](LICENSE).

## Team

**Group 10** — Software Process Management, Part A (DevOps & Infrastructure).

Original repository: [not0aag/FinalProjectGroup10](https://github.com/not0aag/FinalProjectGroup10).
