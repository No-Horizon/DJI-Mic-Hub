# DJI Mic Hub for Linux — local test build

This is an experimental, local Linux port of DJI Mic Hub 1.0.0. It keeps the PySide6 interface and DJI Mic Mini 2S protocol while adding Linux-specific USB access. These changes have not been published and are not an official Linux release.

**First test target:** Ubuntu 24.04 LTS x86-64, Python 3.12, desktop X11 or Wayland session.

## Linux adaptations

- Linux uses the system `libusb-1.0` library instead of the Windows DLL bundled through `libusb-package`.
- Linux selects the USB interface descriptor that actually exposes Bulk IN `0x84` and Bulk OUT `0x04`. The verified Windows WinUSB mapping (MI_04 → interface 4 / alt 1) remains unchanged.
- A udev rule is provided for VID `2CA3` and PIDs `4015` / `4115`; the application should not run as root.
- Logs follow `$XDG_STATE_HOME/dji-mic-hub/logs/app.log`, falling back to `~/.local/state/dji-mic-hub/logs/app.log`.
- The storage browser continues to look for TX volumes mounted under common `/media`, `/run/media`, and `/mnt` locations.

## Ubuntu 24.04 setup

### Automated WSL2 setup from Windows

Place the ZIP archive, `DJI-Mic-Hub-v1.0.0-linux-port-test-r1-source.zip.sha256`, and `install-dji-mic-hub-linux-port-to-wsl.ps1` in your Windows Downloads folder. Run this in PowerShell 5.1:

```powershell
Set-Location "$env:USERPROFILE\Downloads"
powershell -NoProfile -ExecutionPolicy Bypass -File ".\install-dji-mic-hub-linux-port-to-wsl.ps1"
```

The script selects Ubuntu 24.04 in WSL, verifies SHA-256, extracts and copies the source into the Linux home directory, installs dependencies into a local `.venv`, and runs tests plus GUI preflight. `sudo` may request your password to install system packages. The script does not invoke Git or publish anything.

### Manual Linux setup

Open a terminal in the project directory:

```bash
chmod +x setup-linux.sh install-udev-linux.sh run-linux.sh test-linux.sh build-linux.sh
./setup-linux.sh
./install-udev-linux.sh
```

After installing the udev rule, **log out and back in** (or restart the WSL2 distro) for `plugdev` membership to take effect.

Run the test suite and GUI import preflight:

```bash
./test-linux.sh
```

Launch:

```bash
./run-linux.sh
```

Build a local PyInstaller portable archive:

```bash
./build-linux.sh
```

The archive is written to `Release/linux/`. These scripts do not commit, upload, or publish anything to GitHub.

## USB access

The udev rule grants access only to USB devices matching the supported Mini 2S VID/PIDs. Do not replace drivers or unbind kernel modules for the entire USB device. The application claims only the interface where the vendor Bulk pair is found; the receiver's regular audio/HID functions should not be reassigned.

For a read-only USB diagnostic before starting the GUI:

```bash
.venv/bin/python scripts/probe_usb.py
```

The probe reads the USB input stream and does not send settings to the receiver.

## WSL2

USB devices are not automatically exposed inside WSL2. Attach the device from Windows using `usbipd-win`, then verify it appears:

```bash
lsusb -d 2ca3:
```

If `udevadm` is unavailable in your WSL session, enable systemd/udev in WSL2 first. Do not use `sudo ./run-linux.sh` as a permanent permissions workaround.

## Verification limits

- The Linux code path is prepared and covered by local interface-selection tests, but physical receiver operation on Linux has not yet been confirmed for this build.
- Ubuntu 24.04 x86-64 is the first target. Other distributions and ARM64 need separate Qt/libusb dependency checks.
- The WAV browser depends on the OS mounting transmitter storage as an ordinary volume.
- Wireless access to TX storage through RX or the radio link remains unimplemented.

## License

The original `LICENSE`, `LICENSE_RU.txt`, and `THIRD_PARTY_NOTICES.md` remain applicable. The Linux port retains the original project terms and third-party notices.
