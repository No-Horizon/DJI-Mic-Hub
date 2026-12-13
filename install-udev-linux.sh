#!/usr/bin/env bash
set -Eeuo pipefail
ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
RULE_SOURCE="$ROOT_DIR/packaging/linux/60-dji-mic-hub.rules"
RULE_TARGET="/etc/udev/rules.d/60-dji-mic-hub.rules"

command -v udevadm >/dev/null 2>&1 || {
  echo "udevadm is unavailable. On WSL2, ensure systemd/udev is enabled; on a normal desktop install udev." >&2
  exit 1
}
command -v getent >/dev/null 2>&1 || { echo "getent is required." >&2; exit 1; }

if ! getent group plugdev >/dev/null 2>&1; then
  if [[ "${EUID}" -eq 0 ]]; then groupadd --system plugdev; else sudo groupadd --system plugdev; fi
fi

if [[ "${EUID}" -eq 0 ]]; then
  install -m 0644 "$RULE_SOURCE" "$RULE_TARGET"
  usermod -aG plugdev "${SUDO_USER:-${USER}}"
  udevadm control --reload-rules
  udevadm trigger --subsystem-match=usb
else
  sudo install -m 0644 "$RULE_SOURCE" "$RULE_TARGET"
  sudo usermod -aG plugdev "${USER}"
  sudo udevadm control --reload-rules
  sudo udevadm trigger --subsystem-match=usb
fi

cat <<'MSG'
DJI Mic Hub udev rule installed.

IMPORTANT: Log out and back in (or restart the WSL2 distro) so the plugdev
membership is applied. Then reconnect the receiver and run ./run-linux.sh.
Do not launch the whole application with sudo.
MSG
