# Developer setup

## Requirements

Install Git, uv 0.13.15, and Node.js 24.24.0. The setup scripts install
Python 3.14.11 through uv; they do not replace the operating system's Python.
Clone the repository and run the following commands from its root.

## Install dependencies

Windows PowerShell:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup.ps1
```

Linux Bash:

```bash
bash -n scripts/setup.sh
bash scripts/setup.sh
```

Setup checks tool versions, installs dependencies from `backend/uv.lock` and
`frontend/package-lock.json`, and installs the pre-commit Git hook. It is safe
to run again.

## Start development servers

```text
uv run --project backend --locked python scripts/dev.py
```

The frontend is at `http://127.0.0.1:5173`. The backend health endpoint is at
`http://127.0.0.1:8000/api/health`. Press Ctrl+C to stop both.

## Run current checks

From `backend`:

```text
uv run --locked pytest -q --cov=app --cov-branch --cov-report=term-missing --cov-fail-under=90
uv run --locked ruff check . ../scripts --config pyproject.toml
uv run --locked ruff format --check . ../scripts --config pyproject.toml
uv run --locked mypy
uv audit --locked
```

From `frontend`:

```text
npm run lint
npm run format:check
npm run build
npm run typecheck
npm run test
npm run test:coverage
npm audit --audit-level=high --include=dev
```

In Windows PowerShell, use `npm.cmd` instead of `npm`. From the repository root,
run `uv run --project backend --locked pre-commit run --all-files` to check
tracked files.

Frontend coverage includes all src files. The initial 80% overall target is a development goal and CI threshold.

## Change dependencies

Use `uv add <package>` from `backend` for a backend dependency, or
`uv add --dev <package>` for a development dependency. Commit the resulting
`pyproject.toml` and `uv.lock` changes together.

Use `npm install <package>` from `frontend` for a frontend dependency. Commit
the resulting `package.json` and `package-lock.json` changes together.
