#!/usr/bin/env bash
# One-time setup: makes sure uv is installed, then installs Python 3.12 and
# the locked game dependencies into .venv/. Safe to run more than once.
set -euo pipefail
cd "$(dirname "$0")"

fail() {
  echo "setup failed: $1 (see README -> Troubleshooting)" >&2
  exit 1
}

if ! command -v uv >/dev/null 2>&1; then
  if [ -x "$HOME/.local/bin/uv" ]; then
    export PATH="$HOME/.local/bin:$PATH"
  else
    echo "Installing uv into ~/.local/bin ..."
    command -v curl >/dev/null 2>&1 || fail "curl is needed to install uv (sudo apt install curl)"
    curl -LsSf https://astral.sh/uv/install.sh | sh || fail "could not install uv"
    export PATH="$HOME/.local/bin:$PATH"
  fi
fi

uv sync || fail "uv sync could not install the dependencies"
echo
echo "All set! Start the game with: ./play.sh"
