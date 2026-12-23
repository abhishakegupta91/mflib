#!/bin/sh
# Everything CI checks, stopping at the first failure. Run before each commit.
set -e
cd "$(dirname "$0")"
PATH="$PWD/.venv/bin:$PATH"
ruff format --check .
ruff check .
mypy
pytest -m "not live"
