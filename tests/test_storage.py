from __future__ import annotations

from datetime import datetime
import os
from pathlib import Path
import subprocess
from threading import Event

import pytest

from dji_mic_hub.storage import RecordingEntry, copy_recordings, delete_recordings, rename_recording, scan_recordings


def _sample_drive(root: Path) -> Path:
    drive = root / "NO NAME"
    folder = drive / "TX_MIC001_20261212_120000"
    folder.mkdir(parents=True)
    (folder / "TX01_MIC001_20261212_120025_orig.wav").write_bytes(b"original-wave")
    (folder / "TX01_MIC001_20261212_120025_edit.wav").write_bytes(b"edited-wave")
    (folder / "TX02_MIC002_20261212_120100_orig.wav").write_bytes(b"second-tx")
    (folder / ".hidden.wav").write_bytes(b"hidden")
    (drive / "DCIM").mkdir()
    (drive / "DCIM" / "not-a-recording.wav").write_bytes(b"ignore")
    return drive


def test_scan_finds_only_wav_files_in_standard_min2s_recording_folders(tmp_path: Path):
    drive = _sample_drive(tmp_path)
    entries = scan_recordings([drive])

    assert len(entries) == 3
    assert {entry.kind for entry in entries} == {"orig", "edit"}
    assert {entry.transmitter_slot for entry in entries} == {1, 2}
    assert all(entry.volume == drive for entry in entries)
    assert all(entry.recorded_at == datetime(2026, 12, 12, 12, entry.recorded_at.minute, entry.recorded_at.second) for entry in entries)


def test_copy_preserves_day_folder_verifies_size_and_never_overwrites(tmp_path: Path):
    drive = _sample_drive(tmp_path)
    entries = scan_recordings([drive])
    destination = tmp_path / "export"
    reports: list[tuple[int, int, str]] = []

    copied, errors = copy_recordings(
        entries,
        destination,
        progress=lambda done, total, name: reports.append((done, total, name)),
    )

    assert len(copied) == 3
    assert not errors
    assert all(path.parent.name == "2026-12-12" for path in copied)
    assert all(path.exists() and not path.name.endswith(".part") for path in copied)
    assert sum(path.stat().st_size for path in copied) == sum(entry.size for entry in entries)
    assert reports and reports[-1][0] == reports[-1][1]

    second_copy, second_errors = copy_recordings(entries, destination)
    assert not second_errors
    assert len(second_copy) == 3
    assert all(" (1)" in path.stem for path in second_copy)


def test_cancelled_copy_does_not_leave_partial_file(tmp_path: Path):
    drive = _sample_drive(tmp_path)
    entries = scan_recordings([drive])
    cancel = Event()
    cancel.set()
    destination = tmp_path / "cancelled"

    copied, errors = copy_recordings(entries, destination, cancel=cancel)

    assert not copied
    assert not errors
    assert not list(destination.rglob("*.part")) if destination.exists() else True


def _make_directory_redirect(link: Path, target: Path) -> None:
    """Create a directory symlink, falling back to an unprivileged Win junction."""
    try:
        link.symlink_to(target, target_is_directory=True)
        return
    except (OSError, NotImplementedError):
        if os.name == "nt":
            # Directory junctions do not require the Windows symbolic-link privilege.
            result = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(link), str(target)],
                capture_output=True, text=True, check=False,
            )
            if result.returncode == 0 and link.exists():
                return
        pytest.skip("This Windows account cannot create directory symlinks or junctions.")


def test_scanner_ignores_symlinked_or_junctioned_recording_folders(tmp_path: Path):
    drive = _sample_drive(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    external_file = outside / "TX03_MIC003_20261212_120200_orig.wav"
    external_file.write_bytes(b"outside")
    folder = drive / "TX_MIC003_20261212_120200"
    _make_directory_redirect(folder, outside)

    entries = scan_recordings([drive])
    assert len(entries) == 3
    assert all(entry.path != external_file for entry in entries)


def test_scanner_ignores_symlinked_recording_files(tmp_path: Path):
    drive = _sample_drive(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    external_file = outside / "TX04_MIC004_20261212_120300_orig.wav"
    external_file.write_bytes(b"outside")
    regular_folder = drive / "TX_MIC001_20261212_120000"
    try:
        (regular_folder / external_file.name).symlink_to(external_file)
    except (OSError, NotImplementedError):
        pytest.skip("This Windows account cannot create file symlinks.")

    entries = scan_recordings([drive])
    assert len(entries) == 3
    assert all(entry.path != external_file for entry in entries)


def test_scan_groups_files_by_tx_before_sorting_newest_first_within_each_tx(tmp_path: Path):
    drive = tmp_path / "MIXED"
    folder = drive / "TX_MIC001_20261212_120000"
    folder.mkdir(parents=True)
    files = [
        ("TX02_MIC002_20261212_150000_orig.wav", b"tx2-new"),
        ("TX01_MIC001_20261212_090000_orig.wav", b"tx1-old"),
        ("TX02_MIC002_20261212_080000_edit.wav", b"tx2-old"),
        ("TX01_MIC001_20261212_160000_edit.wav", b"tx1-new"),
    ]
    for name, payload in files:
        (folder / name).write_bytes(payload)

    entries = scan_recordings([drive])
    assert [entry.transmitter_slot for entry in entries] == [1, 1, 2, 2]
    assert [entry.path.name for entry in entries] == [
        "TX01_MIC001_20261212_160000_edit.wav",
        "TX01_MIC001_20261212_090000_orig.wav",
        "TX02_MIC002_20261212_150000_orig.wav",
        "TX02_MIC002_20261212_080000_edit.wav",
    ]

def test_rename_recording_keeps_wav_bytes_and_stays_in_tx_folder(tmp_path: Path):
    drive = _sample_drive(tmp_path)
    entries = scan_recordings([drive])
    source = next(entry for entry in entries if entry.kind == "orig")
    original_bytes = source.path.read_bytes()

    renamed = rename_recording(source, "Interview_take_01")

    assert renamed.name == "Interview_take_01.wav"
    assert renamed.parent == source.path.parent
    assert renamed.read_bytes() == original_bytes
    assert not source.path.exists()
    rescanned = scan_recordings([drive])
    renamed_entry = next(entry for entry in rescanned if entry.path == renamed)
    assert renamed_entry.kind == "other"


def test_rename_recording_preserves_extension_and_refuses_overwrite(tmp_path: Path):
    drive = _sample_drive(tmp_path)
    entries = scan_recordings([drive])
    source = next(entry for entry in entries if entry.kind == "orig")
    collision = source.path.with_name("Existing.wav")
    collision.write_bytes(b"keep-existing")

    with pytest.raises(FileExistsError):
        rename_recording(source, "Existing")

    assert source.path.exists()
    assert collision.read_bytes() == b"keep-existing"
    renamed = rename_recording(source, "new-name.WAV")
    assert renamed.name == "new-name.wav"
    assert renamed.exists()


@pytest.mark.parametrize("bad_name", ["../escape", "sub\\folder", "bad?.wav", "CON", "take.txt", "trailing."])
def test_rename_recording_rejects_unsafe_or_non_wav_names(tmp_path: Path, bad_name: str):
    drive = _sample_drive(tmp_path)
    source = next(entry for entry in scan_recordings([drive]) if entry.kind == "orig")
    with pytest.raises(ValueError):
        rename_recording(source, bad_name)
    assert source.path.exists()


def test_delete_recordings_only_removes_selected_wavs(tmp_path: Path):
    drive = _sample_drive(tmp_path)
    entries = scan_recordings([drive])
    selected = [next(entry for entry in entries if entry.kind == "orig")]
    kept = {entry.path for entry in entries if entry not in selected}
    non_recording = drive / "TX_MIC001_20261212_120000" / "notes.txt"
    non_recording.write_text("keep", encoding="utf-8")

    deleted, errors = delete_recordings(selected)

    assert deleted == [selected[0].path]
    assert not errors
    assert not selected[0].path.exists()
    assert all(path.exists() for path in kept)
    assert non_recording.read_text(encoding="utf-8") == "keep"


def test_delete_rejects_forged_entry_outside_tx_folder(tmp_path: Path):
    drive = _sample_drive(tmp_path)
    external = tmp_path / "outside.wav"
    external.write_bytes(b"do not delete")
    forged = RecordingEntry(
        path=external, volume=drive, transmitter_slot=None, recorded_at=None,
        kind="other", size=external.stat().st_size, modified_at=datetime.now(),
    )

    deleted, errors = delete_recordings([forged])

    assert not deleted
    assert len(errors) == 1
    assert external.read_bytes() == b"do not delete"



def test_delete_refuses_symlinked_wav_and_keeps_external_target(tmp_path: Path):
    drive = _sample_drive(tmp_path)
    folder = drive / "TX_MIC001_20261212_120000"
    external = tmp_path / "external.wav"
    external.write_bytes(b"outside target")
    link = folder / "TX09_MIC009_20261212_120300_orig.wav"
    try:
        link.symlink_to(external)
    except (OSError, NotImplementedError):
        pytest.skip("This account cannot create file symlinks.")
    forged = RecordingEntry(
        path=link, volume=drive, transmitter_slot=9, recorded_at=None,
        kind="orig", size=external.stat().st_size, modified_at=datetime.now(),
    )

    deleted, errors = delete_recordings([forged])

    assert not deleted
    assert len(errors) == 1
    assert link.is_symlink()
    assert external.read_bytes() == b"outside target"
