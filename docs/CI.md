# CI and automated checks

GitHub Actions runs [the CI workflow](../.github/workflows/ci.yml) on every
push and pull request. It has three independent jobs on Ubuntu.

## Backend

- **uv** installs the versions in `backend/uv.lock` and checks dependencies for
  known vulnerabilities.
- **Pytest and pytest-cov** run the tests and measure coverage. CI requires at
  least 90% overall backend coverage.
- **Ruff** checks Python lint rules, imports, security rules, and formatting.
- **Mypy** checks Python types.

## Frontend

- **npm ci** installs the versions in `frontend/package-lock.json`. **npm audit**
  checks for high and critical vulnerabilities.
- **Vitest and React Testing Library** run component tests and report coverage.
  There is no frontend coverage threshold yet.
- **ESLint** checks TypeScript and React code. **Prettier** checks TypeScript formatting.
- **TypeScript and Vite** check types and build the production frontend.

## Other automation

- **Gitleaks** scans Git history for accidentally committed secrets in CI.
- **pre-commit** runs quick checks before local commits.
- **Dependabot** checks weekly for updates to Python and npm packages, GitHub
  Actions, and pre-commit hooks.
