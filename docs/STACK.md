# Technology stack

This lists the project's direct dependencies and configured tools. Exact package
versions are recorded in `backend/uv.lock` and `frontend/package-lock.json`.

## Application

| Technology                                                              | What it does                                                                                    |
| ----------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| Python 3.14.11                                                          | Runs the backend.                                                                               |
| FastAPI                                                                 | Defines the HTTP API.                                                                           |
| Uvicorn                                                                 | Serves the FastAPI application.                                                                 |
| SQLAlchemy                                                              | Provides database connections and a Python object interface for data. Installed; no models yet. |
| Alembic                                                                 | Tracks database schema changes. Installed; migrations are not configured yet.                   |
| SQLite                                                                  | Planned local database; no persistent database is in use yet.                                   |
| Node.js 24.24.0 and npm                                                 | Run frontend tools and manage JavaScript packages.                                              |
| TypeScript                                                              | Adds type checking to frontend code.                                                            |
| React and React DOM                                                     | Define UI components and render them in the browser.                                            |
| MUI (`@mui/material`) and Emotion (`@emotion/react`, `@emotion/styled`) | Provide UI components and styling.                                                              |
| Vite and `@vitejs/plugin-react`                                         | Run the development server and build the frontend.                                              |

## Testing and code quality

| Technology                                                                                                           | What it does                                                 |
| -------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------ |
| Pytest and pytest-cov                                                                                                | Run backend tests and report coverage.                       |
| HTTPX                                                                                                                | Supports HTTP requests in backend tests.                     |
| Ruff                                                                                                                 | Lints and formats Python code.                               |
| Mypy                                                                                                                 | Checks Python types.                                         |
| Vitest and `@vitest/coverage-v8`                                                                                     | Run frontend tests and report coverage.                      |
| React Testing Library and `@testing-library/dom`                                                                     | Test rendered components and user-visible behavior.          |
| jsdom                                                                                                                | Provides a simulated browser environment for frontend tests. |
| ESLint, `@eslint/js`, `typescript-eslint`, `eslint-plugin-react-hooks`, `eslint-plugin-react-refresh`, and `globals` | Check JavaScript, TypeScript, and React code.                |
| Prettier                                                                                                             | Formats frontend code.                                       |
| `@types/node`, `@types/react`, and `@types/react-dom`                                                                | Provide TypeScript types for Node.js and React.              |
| pre-commit                                                                                                           | Runs local checks before commits.                            |
| setuptools                                                                                                           | Builds the backend Python package.                           |

## Dependency management and automation

| Technology                 | What it does                                         |
| -------------------------- | ---------------------------------------------------- |
| uv                         | Installs Python and locked backend dependencies.     |
| npm                        | Installs locked frontend dependencies with `npm ci`. |
| Git and GitHub             | Track code and host pull requests.                   |
| GitHub Actions             | Runs tests, quality checks, builds, and scans in CI. |
| Dependabot                 | Proposes dependency and tooling updates.             |
| Gitleaks                   | Scans Git history for committed secrets.             |
| `uv audit` and `npm audit` | Check dependencies for known vulnerabilities.        |

Hardware, voice, calendar, and production deployment technologies in the roadmap
are not part of the current application stack.
