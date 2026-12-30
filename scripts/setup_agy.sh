#!/usr/bin/env bash
# Idempotent Google Antigravity CLI (agy) setup for Render and local use.
#
# Official Linux install (verified from https://antigravity.google/download/):
#   curl -fsSL https://antigravity.google/cli/install.sh | bash
# The installer also accepts --dir to choose the binary location.
#
# Usage:
#   bash scripts/setup_agy.sh                 # install if needed + write settings
#   bash scripts/setup_agy.sh --runtime-only  # PATH/settings only (no download)
#
# Environment:
#   AGY_INSTALL_DIR       Override binary directory (default: <repo>/.local/bin)
#   AGY_INSTALL_URL       Override installer URL
#   AGY_SETUP_REQUIRED=1  Fail the script if install is unsuccessful
#   GEMINI_API_KEY        Read by agy at runtime; never written by this script
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RUNTIME_ONLY=0
for arg in "$@"; do
  case "$arg" in
    --runtime-only) RUNTIME_ONLY=1 ;;
    -h|--help)
      sed -n '2,20p' "$0"
      exit 0
      ;;
    *)
      echo "Unknown argument: $arg" >&2
      exit 2
      ;;
  esac
done

INSTALL_DIR="${AGY_INSTALL_DIR:-$ROOT/.local/bin}"
INSTALL_URL="${AGY_INSTALL_URL:-https://antigravity.google/cli/install.sh}"
PYTHON_BIN="${PYTHON_BIN:-python3}"
if [[ -x "$ROOT/.venv/bin/python" ]]; then
  PYTHON_BIN="$ROOT/.venv/bin/python"
fi

mkdir -p "$INSTALL_DIR"
export PATH="$INSTALL_DIR:${HOME}/.local/bin:${PATH}"
export AGY_INSTALL_DIR="$INSTALL_DIR"

install_agy() {
  if [[ -x "$INSTALL_DIR/agy" ]]; then
    echo "agy already installed at $INSTALL_DIR/agy"
    return 0
  fi
  if command -v agy >/dev/null 2>&1; then
    echo "agy already available on PATH: $(command -v agy)"
    return 0
  fi

  echo "Installing Google Antigravity CLI from $INSTALL_URL into $INSTALL_DIR"
  if ! command -v curl >/dev/null 2>&1; then
    echo "Warning: curl is not available; skipping agy install." >&2
    return 1
  fi

  # Official installer; --dir keeps the binary inside the project so Render
  # build artifacts can include it.
  if curl -fsSL "$INSTALL_URL" | bash -s -- --dir "$INSTALL_DIR"; then
    if [[ -x "$INSTALL_DIR/agy" ]]; then
      echo "agy installed at $INSTALL_DIR/agy"
      return 0
    fi
  fi

  echo "Warning: Antigravity CLI install did not produce $INSTALL_DIR/agy" >&2
  return 1
}

if [[ "$RUNTIME_ONLY" -eq 0 ]]; then
  if ! install_agy; then
    if [[ "${AGY_SETUP_REQUIRED:-}" == "1" ]]; then
      echo "AGY_SETUP_REQUIRED=1 and agy install failed." >&2
      exit 1
    fi
    echo "Continuing without agy; the MCP server can still start." >&2
  fi
fi

# Always refresh settings.json. HOME on Render is ephemeral across restarts.
PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}" "$PYTHON_BIN" "$ROOT/scripts/write_agy_settings.py"
