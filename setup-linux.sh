#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

log() { printf '\n\033[1;36m[DJI Mic Hub]\033[0m %s\n' "$*"; }
die() { printf '\n\033[1;31m[ERROR]\033[0m %s\n' "$*" >&2; exit 1; }

if [[ "$(uname -s)" != "Linux" ]]; then
  die "This setup script is for Linux only."
fi
if [[ "$(uname -m)" != "x86_64" && "$(uname -m)" != "aarch64" ]]; then
  die "Supported architectures for this first Linux test are x86_64 and aarch64; detected: $(uname -m)."
fi

PYTHON_BIN="${PYTHON_BIN:-python3}"
command -v "$PYTHON_BIN" >/dev/null 2>&1 || die "Python 3 is missing. Install Python 3.12 or newer first."
"$PYTHON_BIN" - <<'PY' || exit 1
import sys
if not ((3, 12) <= sys.version_info[:2] < (3, 14)):
    raise SystemExit(f"DJI Mic Hub needs Python >=3.12,<3.14; found {sys.version.split()[0]}")
print(f"Using Python {sys.version.split()[0]}")
PY

if command -v apt-get >/dev/null 2>&1; then
  PACKAGES=(
    python3-venv python3-pip
    libusb-1.0-0 libusb-1.0-0-dev
    libgl1 libegl1 libopengl0 libdbus-1-3 libfontconfig1 libfreetype6
    libx11-xcb1 libxcb-cursor0 libxcb-util1 libxcb-xinput0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1
    libxcb-randr0 libxcb-render-util0 libxcb-shape0 libxcb-shm0 libxcb-sync1
    libxcb-xfixes0 libxcb-xinerama0 libxcb-xkb1 libxkbcommon0 libxkbcommon-x11-0
  )
  log "Installing Linux USB and Qt runtime libraries (sudo may ask for your password)."
  if [[ "${EUID}" -eq 0 ]]; then
    apt-get update
    apt-get install -y "${PACKAGES[@]}"
  elif command -v sudo >/dev/null 2>&1; then
    sudo apt-get update
    sudo apt-get install -y "${PACKAGES[@]}"
  else
    die "Install these system packages as an administrator: ${PACKAGES[*]}"
  fi
else
  log "apt-get not found. Make sure libusb-1.0 and the Qt xcb runtime dependencies are installed."
fi

if [[ ! -d .venv ]]; then
  log "Creating the local Python virtual environment."
  "$PYTHON_BIN" -m venv .venv
fi

log "Installing the application and test dependencies into .venv."
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e '.[dev]'
.venv/bin/python -m pip check

log "Checking the Linux libusb1 backend and Qt GUI imports."
.venv/bin/python - <<'PY'
from dji_mic_hub.transport.usb_backend import _get_backend
backend, library = _get_backend()
print(f"libusb backend: {type(backend).__name__}; library: {library}")
from PySide6.QtWidgets import QApplication
print("PySide6 GUI imports: OK")
PY

log "Setup complete. Next: ./install-udev-linux.sh, then ./test-linux.sh and ./run-linux.sh."
