# DJI Mic Hub

**Version:** 1.0.0<br>
**Author / Rights holder:** Vladimir Sergeyevich Litovchenko<br>
**Publisher:** No horizon<br>
**Hardware target:** DJI Mic Mini 2S receiver connected over USB<br>
**Platform:** Windows 11 x64 (hardware-tested); Linux x86_64 (experimental preview; native Linux testing not completed)<br>
**Runtime / build:** Windows: Python 3.13 · Linux: Python 3.12 · PySide6 / Qt 6 · PyUSB · libusb

**Language:** [Русский](README_RU.md)

> **Independent community project.** DJI Mic Hub is not made by, affiliated with, endorsed by, or supported by DJI. DJI and DJI Mic are trademarks and product names of their respective owners; they are used only to identify compatible hardware.

![DJI Mic Mini 2S](docs/images/dji_mic_mini_2s.jpg)

## Overview

DJI Mic Hub is a desktop application for monitoring and configuring a **DJI Mic Mini 2S receiver connected to the computer by USB**. The application communicates through the receiver's USB vendor-control interface. It does not use Bluetooth for normal device control. Windows 11 x64 is the hardware-tested platform; the Linux x86_64 build is an experimental preview.

The supported hardware target is **DJI Mic Mini 2S only**. Compatibility with DJI Mic, DJI Mic 2, DJI Mic Mini, DJI Mic 3, or other hardware revisions is not claimed. A matching USB vendor/product ID alone is not treated as sufficient identification: the application checks the reported device identity before sending control commands.

> **Linux preview — experimental:** The Linux x86_64 package is provided as an experimental preview under the same application version, 1.0.0. Automated checks (134 tests and GUI preflight) passed in Ubuntu 24.04 under WSL2. It has **not** been run on a native Linux installation, and physical USB communication with a DJI Mic Mini 2S receiver/transmitters has **not** been verified. Linux operation and hardware compatibility are not guaranteed. Windows 11 x64 remains the only platform with physical-device verification.

## Features

### Receiver and transmitters

- Detects and identifies the Mini 2S receiver over USB.
- Receiver audio modes: Mono, Stereo, and 4CH.
- Receiver options include Safety Track, receiver clipping control, Auto Off, camera-follow power behavior, and Plug-Free External Speaker. The latter can restart the receiver and is presented with a warning.
- Four transmitter address slots (TX1–TX4) with connection state, reported battery level, recording state, and input-level indication.
- Each transmitter card displays its product image, TX slot name, connection state, battery gauge and approximate percentage in the upper-right corner, live input-level meter, recording state, and controls.
- Per-transmitter gain from −12 dB to +12 dB in 1 dB steps, and Voice Tone selection: Standard, Rich, or Bright.
- Shared transmitter controls exposed by the Mini 2S receiver protocol include noise-cancellation mode, Low Cut, clipping control, loudness balance, Auto Off, microphone LED and group vibration. Vibration is represented as one shared TX-group setting because tests on the target receiver showed group-wide behavior.
- TX status expires to Offline after five seconds without confirmed telemetry; stale transmitter indicators are cleared when the receiver USB session ends.

### Internal recording and WAV storage

- Start and stop internal recording on the selected transmitter. Stop uses the addressed TX recording control and is confirmed through device read-back where available.
- Configure recording options exposed by the Mini 2S protocol, including Float32, Edited File, startup/automatic recording, low-power automatic recording, loop recording, and REC Stop Lock.
- View recording/capacity information reported by the receiver.
- Browse WAV files when Windows or Linux has mounted transmitter storage over USB (for example, through the transmitter's magnetic cable or a supported charging case).
- Sort and inspect recordings, open their containing folder, and play a selected WAV inside the storage window when Qt Multimedia is available.
- Copy selected recordings to a folder on the PC, grouped into date folders.
- Rename one selected WAV file while preserving the `.wav` extension, or permanently delete selected WAV files after an explicit confirmation. Rename and delete act on actual files, not temporary copies.
- Format the selected transmitter's memory through a separate destructive action with confirmation. Formatting is not part of the file-browser delete operation.

**Storage limitation:** the file browser operates only on a volume that the operating system has mounted. Wireless file browsing or WAV transfer from a Mini 2S transmitter through the receiver (RX), Bluetooth, or the proprietary TX–RX radio link is not implemented or claimed.

### Interface and diagnostics

- English is the default interface language; Russian and English can be selected in the application. The selected language is saved between launches.
- Dark and light themes, a full-width dashboard, receiver artwork with transmitter status indicators, compact transmitter/recording controls, and a live input-level meter.
- JSON configuration import/export.
- Decoded device state, USB/command log, connection diagnostics, and controlled USB reconnect.
- Device settings are distinguished from confirmed read-back where the protocol provides a corresponding status field; a successful USB write alone is not treated as proof that the hardware applied a setting.

Feature availability and read-back depend on receiver firmware and the protocol fields it reports. See [Known limitations](docs/KNOWN_LIMITATIONS.md).

## Download and installation

Open [GitHub Releases](https://github.com/No-Horizon/DJI-Mic-Hub/releases/tag/v1.0.0). The release provides (installer naming pattern: `DJI-Mic-Hub-*-Setup.exe`):

- **`DJI-Mic-Hub-v1.0.0-Setup.exe`** — Windows installer with English/Russian license pages, Start Menu shortcut, optional desktop shortcut, and uninstaller.
- **`DJI-Mic-Hub-v1.0.0-portable.zip`** — complete portable `onedir` application folder. Extract the whole ZIP and run `DJI Mic Hub.exe` from that folder; do not move the EXE by itself.
- **`DJI-Mic-Hub-v1.0.0-source.zip`** — Windows source code and build scripts.
- **`DJI-Mic-Hub-v1.0.0-Linux-x86_64.tar.gz`** — experimental Linux x86_64 preview package; native Linux and physical-hardware operation are not verified.
- **`SHA256SUMS.txt`** — SHA-256 checksums for the release downloads.

The portable build does not require a separate Python installation. The setup installer is the recommended option for most Windows users.

## Windows USB driver (WinUSB)

DJI Mic Hub uses PyUSB/libusb to access the Mini 2S vendor interface. On the tested Windows configuration, the relevant PnP interface is `MI_04`, displayed as `com.dji.mic`, and it is bound to Microsoft's **WinUSB** driver. The verified USB path is interface 4 / alternate setting 1, Bulk IN `0x84`, Bulk OUT `0x04`.

![Zadig showing WinUSB bound to com.dji.mic (Interface 4)](docs/images/zadig-winusb-interface-4.png)

**Do not install or replace a driver if the application already connects successfully.** If the vendor interface is inaccessible, read the complete [Windows USB driver guide](docs/USB_DRIVER_WINDOWS_EN.md) first. It explains how to identify `MI_04` and use the optional [Zadig](https://zadig.akeo.ie/) utility. Selecting the wrong interface can affect the receiver's normal audio or HID functions. Zadig is not bundled with DJI Mic Hub.

WinUSB is a Microsoft-provided Windows driver. See [Microsoft's WinUSB overview](https://learn.microsoft.com/en-us/windows-hardware/drivers/usbcon/automatic-installation-of-winusb).

## System requirements and verification scope

### Hardware-tested

- Windows 11 x64.
- Python 3.13 x64 for source execution and building.
- A physical DJI Mic Mini 2S receiver connected by USB.
- The receiver's USB vendor interface 4 / alternate setting 1 using WinUSB.

### Linux preview checks only

- Ubuntu 24.04 x86_64 under WSL2.
- Python 3.12, PySide6, Qt Multimedia and the libusb-1.0 backend import successfully.
- 134 automated tests and the offscreen GUI preflight passed.
- No native Linux run or physical DJI Mic USB test has been completed.

### Not fully verified or not claimed

- Windows 10 x64 may work but has not been verified for this release.
- Linux x86_64 is experimental: only automated tests and GUI preflight in Ubuntu 24.04 under WSL2 have passed. Native Linux installation, physical RX/TX USB communication, and real-device operation have not been tested; functionality is not guaranteed.
- Windows on ARM and macOS are not tested.
- TX3/TX4 address slots are implemented and covered by protocol tests; simultaneous operation with four physical transmitters has not been fully hardware-verified.
- Every recording option, storage field, and setting on every receiver firmware revision has not been exhaustively hardware-tested.
- Other DJI Mic product families are outside the supported target.

See [system requirements](docs/SYSTEM_REQUIREMENTS_EN.md) and [known limitations](docs/KNOWN_LIMITATIONS.md) for details.

## Linux USB access (experimental preview)

The Linux build uses the system `libusb-1.0` library and Linux USB-device permissions (udev). **Zadig and the Windows WinUSB driver are Windows-only and must not be installed for Linux.** The Linux package is experimental: no native Linux hardware test has been completed, so successful USB access and device operation are not guaranteed. Follow the Linux-specific instructions included with the package.

## Run from source (Windows)

1. Install Python **3.13 x64** from [python.org](https://www.python.org/downloads/windows/) and enable the Python Launcher (`py.exe`).
2. Download or clone this repository and open PowerShell in its root folder.
3. Run:

```powershell
Set-ExecutionPolicy -Scope Process Bypass -Force
.\setup.ps1
.\test.ps1
.\run.ps1
```

To run the preflight checks and build the portable Windows application:

```powershell
.\bootstrap.ps1 -Build
```

To build and launch the new portable executable:

```powershell
.\bootstrap.ps1 -Build -LaunchAfterBuild
```

Build output is placed in `Release\windows\`. The recommended `onedir` build keeps Qt and other shared libraries separate so that LGPL-covered components remain replaceable. To build the application folder and bilingual installer directly, use `build-release.ps1` after installing [Inno Setup](https://jrsoftware.org/isinfo.php).

## Diagnostics

The application log is stored at:

```text
%LOCALAPPDATA%\DJI Mic Hub\logs\app.log
```

To display recent entries in PowerShell:

```powershell
Get-Content "$env:LOCALAPPDATA\DJI Mic Hub\logs\app.log" -Tail 160
```

If connection fails, close other applications that might own the receiver's vendor interface, including older DJI Mic control applications and connected WebUSB browser tabs. Collect the log before changing driver bindings.

## Project layout

```text
main.py
├── dji_mic_hub/
│   ├── protocol/    DUML framing, CRC, Mini 2S decoder, and setting rules
│   ├── transport/   PyUSB/libusb backend, USB worker, and device service
│   ├── ui/          PySide6 windows, pages, widgets, and themes
│   ├── storage.py   Mounted-volume discovery and WAV file operations
│   └── i18n.py      English/Russian translations and saved language choice
├── assets/          Application, receiver, and transmitter artwork; EXE metadata
├── docs/            Driver, build, protocol, requirements, and limitation guides
├── installer/       Bilingual Inno Setup installer definition
├── scripts/         Preflight, USB probe, release integrity, and license collection
├── tests/           Protocol, storage, USB, and UI regression tests
└── third_party/     Applicable third-party license texts and notices
```

## License and acknowledgements

The original DJI Mic Hub components are distributed under the **Limited Proprietary Source-Available License, version 1.0.0**. The license permits the specified non-commercial use, source inspection/modification, and free redistribution under its conditions. **Commercial or business use, paid distribution, and monetization require the Rights Holder's prior written permission.** This is not an OSI-approved Open Source license. Read the complete English [`LICENSE`](LICENSE) or Russian [`LICENSE_RU.txt`](LICENSE_RU.txt) before use or redistribution.

Third-party components retain their own licenses. See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md), [`third_party/`](third_party/), and the `ThirdPartyLicenses` folder shipped with the Windows application.

Research and project references:

- [ne0phyte/dji-mic-mo](https://github.com/ne0phyte/dji-mic-mo) and its upstream lineage [usokawa/dji-mic-mo](https://github.com/usokawa/dji-mic-mo) — Mini 2S USB/DUML protocol research and WebUSB/Python reference. The applicable BSD 2-Clause notice is retained in `third_party/`.
- [ShadowBitBasher/DJI-Mic-Control](https://github.com/ShadowBitBasher/DJI-Mic-Control) — independent desktop/CLI feature and interaction reference, released under The Unlicense. DJI Mic Hub is a separate Python implementation; the Rust/Tauri source tree is not included.
- [PyUSB](https://github.com/pyusb/pyusb), [libusb](https://github.com/libusb/libusb), [libusb-package](https://pypi.org/project/libusb-package/), and [Qt for Python / PySide6](https://doc.qt.io/qtforpython-6/) — application dependencies under their respective licenses.
- [PyInstaller](https://pyinstaller.org/) and [Inno Setup](https://jrsoftware.org/isinfo.php) — build tools; see third-party notices.

Zadig is an optional external utility and is not included in the application package.

## Author and project links

- **Author / Rights holder:** Vladimir Sergeyevich Litovchenko
- **Publisher:** No horizon
- **GitHub:** <https://github.com/No-Horizon/DJI-Mic-Hub>
- **YouTube:** <https://www.youtube.com/@No_horizon>
- **License enquiries / commercial permission:** gorizontam.net@gmail.com
