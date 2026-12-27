#!/usr/bin/env sh
set -eu
cd "$(dirname "$0")/.."
case "${1:-}" in
  --check) uv run --locked python -m journal --check ;;
  "") uv sync --locked
      uv run --locked python -m journal --check
      printf '%s\n' 'Start with: uv run --locked python -m journal' ;;
  *) echo "Usage: sh scripts/install.sh [--check]" >&2; exit 2 ;;
esac
