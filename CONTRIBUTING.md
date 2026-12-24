# Contributing

Thanks for helping improve the Pipeline Status Board.

## Workflow

1. Create a feature branch from `staging` or `main`.
2. Install development dependencies: `pip install -r requirements.txt -r requirements-dev.txt`
3. Make the change and add or update tests.
4. Run the local quality gates:

   ```bash
   ruff check .
   ruff format --check .
   mypy pipeline_board app.py wsgi.py gunicorn.conf.py
   pytest --cov=pipeline_board --cov-fail-under=90
   ```

5. If the change affects runtime or ports, rebuild with Docker Compose and confirm `/health/ready`.
6. Open a pull request using the template in `.github/pull_request_template.md`.

## Branching

- `feature/*` → pull request
- `staging` → staging workflow
- `main` → production workflow

Do not commit secrets, local SQLite files, or coverage artifacts.
