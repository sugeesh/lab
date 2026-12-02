#!/usr/bin/env bash
# Start Crosstown Heat. Any options are passed through, e.g. ./play.sh --fullscreen
set -euo pipefail
cd "$(dirname "$0")"
if ! command -v uv >/dev/null 2>&1 && [ -x "$HOME/.local/bin/uv" ]; then
  export PATH="$HOME/.local/bin:$PATH"
fi
command -v uv >/dev/null 2>&1 || { echo "uv not found - run ./setup.sh first" >&2; exit 1; }
exec uv run --quiet crosstownheat "$@"
