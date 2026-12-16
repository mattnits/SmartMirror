#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
backend_dir="$repo_root/backend"
frontend_dir="$repo_root/frontend"

for tool in uv node npm; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        printf '%s is missing. See the README quick start.\n' "$tool" >&2
        exit 1
    fi
done

required_node="$(<"$repo_root/.nvmrc")"
actual_node="$(node --version)"
if [[ "$actual_node" != "v$required_node" ]]; then
    printf 'Expected Node v%s; found %s.\n' "$required_node" "$actual_node" >&2
    exit 1
fi

uv_version="$(uv --version)"
if [[ ! "$uv_version" =~ ^uv[[:space:]]0\.13\.15([[:space:]]|$) ]]; then
    printf 'Expected uv 0.13.15; found %s.\n' "$uv_version" >&2
    exit 1
fi

(
    cd -- "$backend_dir"
    uv python install
    uv sync --locked

    required_python="$(<.python-version)"
    actual_python="$(uv run --locked python --version)"
    if [[ "$actual_python" != "Python $required_python" ]]; then
        printf 'Expected Python %s; found %s.\n' "$required_python" "$actual_python" >&2
        exit 1
    fi
)

npm --prefix "$frontend_dir" ci

(
    cd -- "$repo_root"
    uv run --project "$backend_dir" --locked pre-commit install
)

printf 'Development dependencies are ready.\n'
