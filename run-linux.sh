#!/usr/bin/env bash
set -Eeuo pipefail
ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"
[[ -x .venv/bin/python ]] || {
  echo "Virtual environment not found. Run ./setup-linux.sh first." >&2
  exit 1
}
exec .venv/bin/python main.py "$@"
