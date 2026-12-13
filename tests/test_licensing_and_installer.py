from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_source_available_license_is_bilingual_and_versioned():
    en = (ROOT / "LICENSE").read_text(encoding="utf-8-sig")
    ru = (ROOT / "LICENSE_RU.txt").read_text(encoding="utf-8-sig")
    assert "License version: 1.0.0" in en
    assert "Effective date: December 12, 2026" in en
    assert "Copyright holder © 2026 Vladimir Sergeyevich Litovchenko" in en
    assert "Publisher: No horizon" in en
    assert "Commercial Use requires the Rights Holder's prior express written permission" in en
    assert "not an Open Source license approved by the Open Source Initiative (OSI)" in en
    assert "Версия лицензии: 1.0.0" in ru
    assert "Дата вступления в силу: 12 декабря 2026 года" in ru
    assert "Правообладатель © 2026 Владимир Сергеевич Литовченко" in ru
    assert "Издатель: No horizon" in ru
    assert "не является лицензией Open Source, одобренной Open Source Initiative (OSI)" in ru
    assert "BSD 2-Clause License" not in en


def test_inno_setup_has_language_specific_license_pages_and_install_actions():
    iss = (ROOT / "installer" / "DJI-Mic-Hub.iss").read_text(encoding="utf-8-sig")
    assert 'Name: "english"' in iss and 'LicenseFile: "..\\LICENSE"' in iss
    assert 'Name: "russian"' in iss and 'LicenseFile: "..\\LICENSE_RU.txt"' in iss
    assert "PrivilegesRequired=lowest" in iss
    assert "DJI Mic Hub.exe" in iss
    assert "{autoprograms}" in iss and "{autodesktop}" in iss
    assert "UninstallDisplayIcon" in iss
    assert "Source: \"{#AppSourceDir}\\*\"" in iss


def test_project_metadata_does_not_claim_osi_approval():
    pyproject = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'License :: Other/Proprietary License' in pyproject
    assert "OSI Approved" not in pyproject
    assert "Vladimir Sergeyevich Litovchenko" in pyproject


def test_readmes_describe_license_and_setup_installer():
    en = (ROOT / "README.md").read_text(encoding="utf-8")
    ru = (ROOT / "README_RU.md").read_text(encoding="utf-8")
    for content in (en, ru):
        assert "DJI-Mic-Hub-*-Setup.exe" in content
        assert "not an OSI-approved Open Source license" in content or "не лицензия Open Source, одобренная OSI" in content
        assert "LICENSE_RU.txt" in content


def test_third_party_notices_keep_separate_licenses_and_inno_setup_notice():
    notices = (ROOT / "THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")
    assert "ne0phyte/dji-mic-mo" in notices
    assert "PyUSB" in notices and "PySide6" in notices and "libusb" in notices
    assert "Inno Setup 7.1.1" in notices
    assert "limited proprietary source-available license" in notices
