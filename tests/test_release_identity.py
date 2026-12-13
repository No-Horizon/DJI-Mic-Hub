from pathlib import Path
import re

from dji_mic_hub import APP_VERSION_DISPLAY, __version__

ROOT = Path(__file__).resolve().parents[1]


def test_product_version_is_consistently_fixed_to_1_0_0():
    assert APP_VERSION_DISPLAY == "1.0.0"
    assert __version__ == "1.0.0"
    assert 'version = "1.0.0"' in (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert '#define AppVersion "1.0.0"' in (ROOT / "installer/DJI-Mic-Hub.iss").read_text(encoding="utf-8")
    assert "VersionInfoVersion=1.0.0.0" in (ROOT / "installer/DJI-Mic-Hub.iss").read_text(encoding="utf-8")
    assert "default: 'v1.0.0'" in (ROOT / ".github/workflows/release-windows.yml").read_text(encoding="utf-8")


def test_public_release_documents_do_not_refer_to_superseded_product_versions():
    old_product_version = re.compile(r"(?<!\d)1\.0\.[12](?!\d)")
    docs = [
        ROOT / "README.md", ROOT / "README_RU.md", ROOT / "CHANGELOG.md",
        ROOT / "BUILD_REVISION.txt", ROOT / "docs/RELEASE_DESCRIPTION_1.0.0.md",
        ROOT / "docs/RELEASE_NOTES_1.0.0_EN.md", ROOT / "docs/RELEASE_NOTES_1.0.0_RU.md",
        ROOT / ".github/workflows/release-windows.yml",
    ]
    for path in docs:
        assert path.is_file()
        assert old_product_version.search(path.read_text(encoding="utf-8-sig")) is None, path.name
