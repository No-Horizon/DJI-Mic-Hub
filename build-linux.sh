#!/usr/bin/env bash
set -Eeuo pipefail
ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"
[[ -x .venv/bin/python ]] || { echo "Run ./setup-linux.sh first." >&2; exit 1; }

.venv/bin/python -m pytest -q
QT_QPA_PLATFORM=offscreen .venv/bin/python scripts/preflight.py
.venv/bin/python -m PyInstaller \
  --noconfirm --clean --windowed \
  --name "DJI Mic Hub" \
  --add-data "assets:assets" \
  --add-data "LICENSE:." \
  --add-data "LICENSE_RU.txt:." \
  --add-data "THIRD_PARTY_NOTICES.md:." \
  --collect-submodules PySide6.QtMultimedia \
  main.py

DIST_DIR="dist/DJI Mic Hub"
[[ -d "$DIST_DIR" ]] || { echo "PyInstaller output not found: $DIST_DIR" >&2; exit 1; }

# Keep the same documentation and license bundle beside the portable app as
# the Windows package, including Qt's license directory from the build venv.
cp README.md README_RU.md README_LINUX_EN.md README_LINUX_RU.md \
  LICENSE LICENSE_RU.txt THIRD_PARTY_NOTICES.md CHANGELOG.md "$DIST_DIR/"
cp -a docs third_party "$DIST_DIR/"
.venv/bin/python scripts/collect_licenses.py "$DIST_DIR/ThirdPartyLicenses"

mkdir -p Release/linux
ARCH="$(uname -m)"
ARCHIVE="Release/linux/DJI-Mic-Hub-v1.0.0-linux-${ARCH}.tar.gz"
COPYFILE_DISABLE=1 tar -czf "$ARCHIVE" -C dist "DJI Mic Hub"
sha256sum "$ARCHIVE" > "${ARCHIVE}.sha256"
printf '\nLinux portable package built locally:\n  %s\n' "$ARCHIVE"
printf 'This script does not upload or publish anything.\n'
