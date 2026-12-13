#!/usr/bin/env bash
set -Eeuo pipefail
ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"
[[ -x .venv/bin/python ]] || { echo "Run ./setup-linux.sh first." >&2; exit 1; }
.venv/bin/python -m pytest -q
QT_QPA_PLATFORM=offscreen .venv/bin/python scripts/preflight.py
