"""Copy third-party license files from the active venv into a release folder."""

from __future__ import annotations

import importlib.metadata
import shutil
import sys
from pathlib import Path


PACKAGE_NAMES = (
    "PySide6",
    "PySide6_Essentials",
    "PySide6_Addons",
    "shiboken6",
    "PyUSB",
    "libusb-package",
    "PyInstaller",
)
LICENSE_MARKERS = ("license", "copying", "notice", "copyright", "patent")


def main() -> int:
    if len(sys.argv) != 2:
        print("Usage: collect_licenses.py DESTINATION")
        return 2

    destination = Path(sys.argv[1]).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    copied: set[str] = set()

    for package_name in PACKAGE_NAMES:
        try:
            dist = importlib.metadata.distribution(package_name)
        except importlib.metadata.PackageNotFoundError:
            continue

        safe_name = package_name.replace("/", "_").replace("\\", "_")
        for item in dist.files or ():
            relative = Path(str(item))
            if not any(marker in relative.name.lower() for marker in LICENSE_MARKERS):
                continue
            source = Path(dist.locate_file(item))
            if not source.is_file():
                continue
            key = f"{safe_name}/{relative.name}"
            if key in copied:
                continue
            target_dir = destination / safe_name
            target_dir.mkdir(parents=True, exist_ok=True)
            target = target_dir / relative.name
            shutil.copy2(source, target)
            copied.add(key)

    # Python's redistributable runtime/standard library license is commonly
    # installed at the base prefix. Include it when building a frozen package.
    python_license_candidates = (
        Path(sys.base_prefix) / "LICENSE.txt",
        Path(sys.base_prefix) / "LICENSE",
        Path(sys.base_prefix) / "licenses" / "LICENSE.txt",
    )
    for python_license in python_license_candidates:
        if python_license.is_file():
            shutil.copy2(python_license, destination / "Python-LICENSE.txt")
            copied.add("Python-LICENSE.txt")
            break

    # Qt ships a separate license directory alongside its runtime libraries.
    pyside = None
    try:
        pyside = Path(importlib.metadata.distribution("PySide6").locate_file("PySide6/Qt/licenses"))
    except importlib.metadata.PackageNotFoundError:
        pass
    if pyside is not None and pyside.is_dir():
        target = destination / "PySide6-Qt-licenses"
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(pyside, target)
        copied.add("PySide6-Qt-licenses/")

    print(f"Copied {len(copied)} third-party license file(s) to {destination}")
    if not copied:
        print("WARNING: package-specific license files were not found in the environment.")
        print("Keep THIRD_PARTY_NOTICES.md and inspect package metadata before binary redistribution.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
