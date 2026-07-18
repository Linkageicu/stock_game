# Repository Guidelines

## Project Structure & Module Organization

This repository is a Python stock strategy analysis tool with web and CLI entry points. Backend code lives in `backend/`: `app.py` runs Flask, `main.py` provides the CLI, and core modules include `data_fetcher.py`, `strategy.py`, `backtest.py`, `stock_db.py`, and `config.py`. Frontend templates and static assets are in `frontend/templates/` and `frontend/static/`. Project documents and SQL setup files belong in `docs/`. Test and diagnostic scripts live in `backend/tests/`.

## Build, Test, and Development Commands

Create an isolated environment before installing dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
```

Run backend commands from `backend/`. Use `python start.py` for the interactive launcher, `python app.py` for Flask, and `python main.py` for the CLI. Use `PYTHONPATH=. python tests/test_api.py`, `PYTHONPATH=. python tests/test_fetcher.py`, or `PYTHONPATH=. python tests/test_tushare.py` for data-source checks. Build Docker from the repository root with `docker build -t stock-game:latest .`. For syntax checks, run `python -m py_compile *.py tests/*.py` inside `backend/`.

## Coding Style & Naming Conventions

Use standard Python style: 4-space indentation, snake_case for functions and variables, PascalCase for classes, and uppercase constants. Keep route handlers and CLI prompts concise, with Chinese user-facing text consistent with the application. Prefer pandas operations for stock tables over manual list parsing. Avoid broad abstractions unless shared by the web app, CLI, and tests.

## Testing Guidelines

There is no configured pytest suite yet; the existing `test_*.py` files are executable scripts. When changing data fetching, run the relevant script and note whether it used demo data or live network data. When changing strategy or backtest behavior, add focused checks near the affected module or create a new `test_*.py` script with deterministic demo data. Do not make tests depend on live market availability unless the file is explicitly a connectivity diagnostic.

## Commit & Pull Request Guidelines

Use short imperative commit messages such as `Add backtest validation` or `Fix demo stock search`. Pull requests should describe the user-visible change, list commands run, mention demo versus live-data coverage, and include screenshots for changes under `frontend/templates/` or `frontend/static/`.

## Security & Configuration Tips

Do not commit downloaded CSV exports, API tokens, or environment-specific files. MySQL settings are read from `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE`; avoid hard-coding secrets beyond local defaults. Keep network-dependent behavior guarded with clear fallbacks, since the application is expected to run in demo mode without external access.
