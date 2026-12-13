from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EN_REQUIRED = [
    "Limited Proprietary Source-Available License",
    "License version: 1.0.0",
    "Copyright holder © 2026 Vladimir Sergeyevich Litovchenko.",
    "Publisher: No horizon",
    "Commercial Use requires the Rights Holder's prior express written permission.",
    "gorizontam.net@gmail.com",
    "https://www.youtube.com/@No_horizon",
    "https://github.com/No-Horizon/DJI-Mic-Hub",
]
RU_REQUIRED = [
    "ОГРАНИЧЕННАЯ ПРОПРИЕТАРНАЯ ЛИЦЕНЗИЯ С ДОСТУПНЫМ ИСХОДНЫМ КОДОМ",
    "Версия лицензии: 1.0.0",
    "Правообладатель © 2026 Владимир Сергеевич Литовченко.",
    "Издатель: No horizon",
    "Любое коммерческое использование допускается только при наличии предварительного прямого письменного разрешения Правообладателя.",
    "gorizontam.net@gmail.com",
    "https://www.youtube.com/@No_horizon",
    "https://github.com/No-Horizon/DJI-Mic-Hub",
]
THIRD_PARTY_FILES = [
    "third_party/Apache-2.0.txt",
    "third_party/LGPL-2.1.txt",
    "third_party/LGPL-3.0.txt",
    "third_party/LIBUSB-NOTICE.md",
    "third_party/PyUSB-LICENSE.txt",
    "third_party/dji-mic-mo-BSD-2-Clause.txt",
]
NOTICE_MARKERS = [
    "ne0phyte/dji-mic-mo", "usokawa/dji-mic-mo", "BSD 2-Clause",
    "ShadowBitBasher/DJI-Mic-Control", "The Unlicense",
    "PyUSB", "libusb-package", "Apache License 2.0", "LGPL version 2.1",
    "PySide6", "LGPLv3", "GPLv3", "PyInstaller", "bootloader exception",
    "Python 3.13", "Inno Setup 7.1.1", "Zadig", "Vladimir Sergeyevich Litovchenko",
    "No horizon", "gorizontam.net@gmail.com",
]


def main() -> int:
    failures: list[str] = []
    license_en = ROOT / "LICENSE"
    license_ru = ROOT / "LICENSE_RU.txt"
    notices = ROOT / "THIRD_PARTY_NOTICES.md"

    for path, markers in ((license_en, EN_REQUIRED), (license_ru, RU_REQUIRED)):
        if not path.is_file():
            failures.append(f"missing: {path.relative_to(ROOT)}")
            continue
        content = path.read_text(encoding="utf-8-sig", errors="replace")
        for marker in markers:
            if marker.lower() not in content.lower():
                failures.append(f"{path.relative_to(ROOT)}: required legal/identity text missing: {marker}")

    if license_en.is_file() and license_ru.is_file():
        en = license_en.read_text(encoding="utf-8-sig", errors="replace")
        ru = license_ru.read_text(encoding="utf-8-sig", errors="replace")
        for number in range(1, 10):
            if f"{number}. " not in en:
                failures.append(f"LICENSE: section {number} is missing")
            if f"{number}. " not in ru:
                failures.append(f"LICENSE_RU.txt: section {number} is missing")

    for rel in THIRD_PARTY_FILES:
        if not (ROOT / rel).is_file():
            failures.append(f"missing retained third-party license/notice: {rel}")

    if not notices.is_file():
        failures.append("missing: THIRD_PARTY_NOTICES.md")
    else:
        content = notices.read_text(encoding="utf-8-sig", errors="replace")
        for marker in NOTICE_MARKERS:
            if marker not in content:
                failures.append(f"THIRD_PARTY_NOTICES.md: required attribution missing: {marker}")

    # Verify binary packaging keeps the two original license texts, third-party notices,
    # static third-party license directory and environment-collected runtime licenses.
    build = (ROOT / "build-release.ps1").read_text(encoding="utf-8-sig", errors="replace")
    for marker in ("$License = Join-Path $ProjectRoot 'LICENSE'", "$LicenseRu = Join-Path $ProjectRoot 'LICENSE_RU.txt'",
                   "$Notices = Join-Path $ProjectRoot 'THIRD_PARTY_NOTICES.md'", "$ThirdParty = Join-Path $ProjectRoot 'third_party'",
                   "scripts\\collect_licenses.py", "ThirdPartyLicenses"):
        if marker not in build:
            failures.append(f"build-release.ps1: release bundle does not retain {marker}")

    if failures:
        print("LICENSE CHECK FAILED:")
        for failure in failures:
            print(f" - {failure}")
        return 1

    print("LICENSE CHECK PASSED")
    print("Bilingual custom license identity/terms, third-party license texts, upstream attributions and Windows package inclusion: OK")
    print("Note: this is a repository consistency check, not legal advice or a substitute for reviewing upstream license texts.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
