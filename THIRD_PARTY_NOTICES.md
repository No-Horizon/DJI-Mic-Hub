# Third-party notices and attributions

DJI Mic Hub is an independently developed Python/PySide6 application. This document distinguishes (a) upstream projects used as protocol/feature research references, and (b) software components actually used by the application or its build/release process. The presence of a reference does not imply affiliation or endorsement.

## 1. DJI Mic Mini 2S protocol research: `ne0phyte/dji-mic-mo`

- Repository: <https://github.com/ne0phyte/dji-mic-mo>
- Upstream lineage: <https://github.com/usokawa/dji-mic-mo>
- License notice retained: BSD 2-Clause License
- Copyright notice in the retained upstream notice: `Copyright (c) 2026 usokawa_.`

The Mini 2S protocol implementation and feature mapping were developed with reference to the project's WebUSB implementation, Python CLI and protocol research. DJI Mic Hub has its own Python module layout and USB transport. The retained notice is available in `third_party/dji-mic-mo-BSD-2-Clause.txt` and must accompany source and binary distributions wherever applicable.

## 2. Desktop feature and interaction reference: `ShadowBitBasher/DJI-Mic-Control`

- Repository: <https://github.com/ShadowBitBasher/DJI-Mic-Control>
- License: The Unlicense, <https://github.com/ShadowBitBasher/DJI-Mic-Control/blob/main/LICENSE>

This project was studied as a feature and interaction reference. DJI Mic Hub is a separate Python/PySide6 implementation; the Rust/Tauri source tree is not included in this repository. No claim of affiliation is made.

## 3. PyUSB

- Project: <https://github.com/pyusb/pyusb>
- License: BSD 3-Clause
- Copyright notices: Wander Lairson Costa and PyUSB contributors.

The PyUSB license text is included in `third_party/PyUSB-LICENSE.txt`. Its source and binary redistribution conditions apply to PyUSB itself.

## 4. libusb and `libusb-package`

- Python package: <https://pypi.org/project/libusb-package/>
- libusb project: <https://github.com/libusb/libusb>
- `libusb-package` wrapper: Apache License 2.0
- bundled/shared libusb library: LGPL version 2.1, according to the package and library licensing materials.

The corresponding Apache 2.0 and LGPL 2.1 texts are included in `third_party/`. See `third_party/LIBUSB-NOTICE.md`. The recommended PyInstaller `onedir` package keeps shared libraries separate and replaceable. Exact package/license files used by a binary build are copied to `ThirdPartyLicenses/` by `scripts/collect_licenses.py`.

## 5. PySide6 / Qt for Python

- Project: <https://doc.qt.io/qtforpython-6/>
- License options: LGPLv3, GPLv3 or a commercial Qt license, depending on the selected distribution terms and components.

DJI Mic Hub uses PySide6. The original DJI Mic Hub components are distributed under a limited proprietary source-available license. That license does not relicense Qt or restrict rights granted by Qt's applicable license. The portable release uses the recommended `onedir` packaging mode and keeps Qt shared libraries in separate files. Do not remove Qt DLLs, Qt license files or the `ThirdPartyLicenses/PySide6-Qt-licenses` directory from the portable package. Review Qt's current license and deployment guidance before redistributing modified builds:

- <https://doc.qt.io/qtforpython-6/licenses.html>
- <https://doc.qt.io/qtforpython-6/deployment/index.html>
- <https://www.gnu.org/licenses/lgpl-3.0.html>

## 6. PyInstaller

- Project: <https://pyinstaller.org/>
- License model: GPL-2.0 with a bootloader exception; Apache License 2.0 applies to certain files, as specified by PyInstaller's `COPYING.txt`.

PyInstaller is a build-time packaging tool, not application logic. Its bootloader exception permits distributing applications built from your source code under the application's own license, provided the exception and the licenses of bundled dependencies are respected. The actual build environment's license files are collected into the binary package where available. See <https://pyinstaller.org/en/stable/license.html> and <https://github.com/pyinstaller/pyinstaller/blob/develop/COPYING.txt>.

## 7. Python

DJI Mic Hub is written for Python 3.13. Python's standard library and any Python runtime redistributed with a frozen application remain subject to the Python Software Foundation License and related notices. Python licensing information: <https://docs.python.org/3/license.html>. The release workflow collects the Python runtime license file when it is present in the build environment.

## 8. Zadig (external optional utility)

- Official website: <https://zadig.akeo.ie/>
- License: GPL-3.0-or-later; libwdi components may be under LGPL-3.0-or-later.

Zadig is linked as an optional utility for binding the Windows WinUSB driver to the receiver's vendor interface. It is **not bundled, modified or redistributed** by DJI Mic Hub. Download it from its official website only.

## Inno Setup (build-time installer compiler)

- Project: <https://jrsoftware.org/inno-setup/>
- Version used for release builds: Inno Setup 7.1.1.
- Official downloads and commercial-use guidance: <https://jrsoftware.org/inno-setup/downloads>, <https://jrsoftware.org/inno-setup/purchase> and <https://jrsoftware.org/inno-setup/purchase/terms>.

Inno Setup is used only as a build-time tool to create the Windows installer; it is not bundled as an application component. The vendor says non-commercial users are not being asked to purchase commercial licenses. The vendor requests that commercial users purchase one; its current guidance describes commercial users as for-profit organizations above the stated annual-revenue threshold or individuals/freelancers using it for for-profit work above that threshold. For non-interactive CI use in a commercial context, each concurrently usable CI machine that may invoke the compiler counts as one user. A commercial license is not expected before installers are ready for production use. Re-check the vendor's current terms before commercial or business use, including future CI builds.

## No DJI endorsement

DJI and DJI Mic Mini 2S are referenced solely to identify compatible hardware. DJI is not affiliated with, endorsing, or supporting this community project.

## Project authorship

DJI Mic Hub is authored by **Vladimir Sergeyevich Litovchenko** and published under the name **No horizon**.

- GitHub: <https://github.com/No-Horizon/DJI-Mic-Hub>
- YouTube: <https://www.youtube.com/@No_horizon>
- License enquiries: gorizontam.net@gmail.com
