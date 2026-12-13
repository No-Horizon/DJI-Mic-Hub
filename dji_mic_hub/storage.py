"""Safe discovery and copying of DJI Mic Mini 2S transmitter recordings.

The 2S exposes its internal recordings as ordinary WAV files on a mounted
volume when a transmitter is attached with its magnetic cable or the supported
charging case is connected over USB. This module never formats storage; rename
and delete operations are restricted to explicitly selected WAV files inside
validated TX_MIC recording folders.
"""

from __future__ import annotations

import ctypes
import os
import re
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from threading import Event
from typing import Callable, Iterable

_FOLDER_RE = re.compile(r"^TX_MIC\d{3}_\d{8}_\d{6}$", re.IGNORECASE)
_FILE_RE = re.compile(
    r"^TX(?P<slot>\d{2})_MIC(?P<number>\d{3,})_"
    r"(?P<date>\d{8})_(?P<time>\d{6})_(?P<kind>orig|edit)\.wav$",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class RecordingEntry:
    """One internal recording file discovered on a mounted TX volume."""

    path: Path
    volume: Path
    transmitter_slot: int | None
    recorded_at: datetime | None
    kind: str
    size: int
    modified_at: datetime

    @property
    def display_kind(self) -> str:
        return {
            "orig": "Original",
            "edit": "Edited",
            "other": "WAV",
        }.get(self.kind, "WAV")


def _windows_volume_roots() -> list[Path]:
    """Enumerate available local drive roots without adding dependencies."""
    roots: list[Path] = []
    try:
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        kernel32.GetLogicalDrives.restype = ctypes.c_uint32
        kernel32.GetDriveTypeW.argtypes = [ctypes.c_wchar_p]
        kernel32.GetDriveTypeW.restype = ctypes.c_uint32
        mask = int(kernel32.GetLogicalDrives())
        for index in range(26):
            if not (mask & (1 << index)):
                continue
            root = Path(f"{chr(65 + index)}:\\")
            drive_type = int(kernel32.GetDriveTypeW(str(root)))
            # DRIVE_REMOVABLE=2; DRIVE_FIXED=3. DJI cases may enumerate as
            # either removable or fixed storage depending on their bridge.
            if drive_type in (2, 3):
                roots.append(root)
    except (AttributeError, OSError, TypeError, ValueError, ctypes.ArgumentError):
        return []
    return roots


def discover_volume_roots() -> list[Path]:
    """Find mounted local volumes on Windows, macOS and common Linux setups."""
    if os.name == "nt":
        return _windows_volume_roots()

    candidates: list[Path] = []
    for base in (Path("/Volumes"), Path("/media"), Path("/run/media"), Path("/mnt")):
        try:
            if not base.is_dir():
                continue
            for child in base.iterdir():
                if child.is_dir():
                    candidates.append(child)
                    try:
                        candidates.extend(p for p in child.iterdir() if p.is_dir())
                    except OSError:
                        pass
        except OSError:
            continue
    return list(dict.fromkeys(candidates))


def _is_link_or_junction(path: Path) -> bool:
    """Return True for symbolic links and Windows directory junctions.

    Python 3.12+ exposes ``Path.is_junction`` on Windows. The extra check is
    important because junctions can be created without the symlink privilege
    and otherwise look like ordinary directories to ``is_symlink``.
    """
    try:
        if path.is_symlink():
            return True
        is_junction = getattr(path, "is_junction", None)
        if callable(is_junction) and is_junction():
            return True
    except OSError:
        # Fail closed when link metadata cannot be inspected.
        return True
    return False


def _entry_from_path(path: Path, volume: Path) -> RecordingEntry | None:
    try:
        if _is_link_or_junction(path):
            return None
        stat = path.stat()
        if not path.is_file() or stat.st_size <= 0:
            return None
    except OSError:
        return None

    match = _FILE_RE.match(path.name)
    slot: int | None = None
    recorded_at: datetime | None = None
    kind = "other"
    if match:
        slot = int(match.group("slot"))
        try:
            recorded_at = datetime.strptime(
                match.group("date") + match.group("time"), "%Y%m%d%H%M%S"
            )
        except ValueError:
            recorded_at = None
        kind = match.group("kind").lower()

    try:
        modified = datetime.fromtimestamp(stat.st_mtime)
    except (OSError, OverflowError, ValueError):
        modified = datetime.min

    return RecordingEntry(
        path=path,
        volume=volume,
        transmitter_slot=slot,
        recorded_at=recorded_at,
        kind=kind,
        size=stat.st_size,
        modified_at=modified,
    )


def scan_recordings(roots: Iterable[Path] | None = None) -> list[RecordingEntry]:
    """Find WAV recordings in the standard TX_MIC recording folders."""
    entries: list[RecordingEntry] = []
    for root in roots if roots is not None else discover_volume_roots():
        try:
            if not root.is_dir():
                continue
            folders = [
                child for child in root.iterdir()
                if not _is_link_or_junction(child) and child.is_dir() and _FOLDER_RE.match(child.name)
            ]
        except OSError:
            continue

        for folder in folders:
            try:
                files = list(folder.iterdir())
            except OSError:
                continue
            for path in files:
                if path.suffix.lower() != ".wav" or path.name.startswith("."):
                    continue
                entry = _entry_from_path(path, root)
                if entry is not None:
                    entries.append(entry)

    # Group the list by physical transmitter first.  Within each TX, show the
    # newest recordings first; do not interleave TX1/TX2 by global timestamp.
    def _default_order(item: RecordingEntry) -> tuple[int, float, str, str]:
        stamp = item.recorded_at or item.modified_at
        try:
            timestamp = stamp.timestamp()
        except (OSError, OverflowError, ValueError):
            timestamp = 0.0
        return (
            item.transmitter_slot if item.transmitter_slot is not None else 99,
            -timestamp,
            item.path.name.casefold(),
            str(item.volume).casefold(),
        )

    entries.sort(key=_default_order)
    return entries


def _unique_destination(path: Path) -> Path:
    if not path.exists():
        return path
    stem, suffix = path.stem, path.suffix
    index = 1
    while True:
        candidate = path.with_name(f"{stem} ({index}){suffix}")
        if not candidate.exists():
            return candidate
        index += 1



_INVALID_WINDOWS_FILENAME = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED_WINDOWS_STEMS = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}


def _validated_mutation_path(entry: RecordingEntry) -> Path:
    """Validate that an entry is a real WAV directly inside a scanned TX folder.

    Mutating operations deliberately accept only the standard one-folder-deep
    TX_MIC... layout. This prevents a forged/stale entry from targeting an
    arbitrary file elsewhere on the PC or following a symlink/junction.
    """
    if not isinstance(entry, RecordingEntry):
        raise TypeError("Expected a RecordingEntry from the storage scanner.")

    path = entry.path
    volume = entry.volume
    if path.suffix.casefold() != ".wav":
        raise ValueError("Only WAV recordings can be changed.")

    try:
        if _is_link_or_junction(path) or _is_link_or_junction(path.parent):
            raise ValueError("Symbolic links and directory junctions are not allowed.")
        if not path.is_file():
            raise FileNotFoundError(f"Recording no longer exists: {path.name}")
        if not path.parent.is_dir() or not volume.is_dir():
            raise FileNotFoundError("The TX storage volume or recording folder is unavailable.")
        resolved_volume = volume.resolve(strict=True)
        resolved_folder = path.parent.resolve(strict=True)
        resolved_path = path.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise OSError(f"Could not safely access {path.name}: {exc}") from exc

    if not _FOLDER_RE.fullmatch(path.parent.name):
        raise ValueError("The file is not inside a standard Mini 2S TX_MIC recording folder.")
    if resolved_folder.parent != resolved_volume or resolved_path.parent != resolved_folder:
        raise ValueError("The recording is outside the expected TX storage folder.")
    return path


def _normalise_recording_filename(new_name: str) -> str:
    value = str(new_name).strip()
    if not value or value in {".", ".."}:
        raise ValueError("Enter a non-empty recording name.")
    if _INVALID_WINDOWS_FILENAME.search(value):
        raise ValueError('The name contains characters that are not valid in Windows filenames.')
    if value.endswith((".", " ")):
        raise ValueError("A filename cannot end with a space or a dot.")

    suffix = Path(value).suffix
    if suffix and suffix.casefold() != ".wav":
        raise ValueError("The recording must keep the .wav extension.")
    stem = value[:-4] if suffix else value
    stem = stem.strip()
    if not stem or stem.endswith((".", " ")):
        raise ValueError("Enter a valid WAV filename.")
    if stem.split(".", 1)[0].upper() in _RESERVED_WINDOWS_STEMS:
        raise ValueError("This name is reserved by Windows and cannot be used.")
    if len(stem) > 180:
        raise ValueError("The recording name is too long (maximum 180 characters).")
    return stem + ".wav"


def rename_recording(entry: RecordingEntry, new_name: str) -> Path:
    """Rename one WAV file on its mounted TX volume without replacing another file.

    The destination always remains in the same TX_MIC folder and keeps the WAV
    extension. Windows' native rename operation fails rather than overwriting an
    existing destination; a case-insensitive preflight also protects FAT/exFAT.
    """
    source = _validated_mutation_path(entry)
    filename = _normalise_recording_filename(new_name)
    target = source.with_name(filename)

    if target.name == source.name:
        return source
    if target.name.casefold() == source.name.casefold():
        raise ValueError("A case-only rename is not supported on the TX storage volume.")

    try:
        for sibling in source.parent.iterdir():
            if sibling.name.casefold() == target.name.casefold():
                raise FileExistsError(f"A recording named '{target.name}' already exists.")
        renamed = source.rename(target)
    except OSError:
        raise
    return renamed


def delete_recordings(entries: Iterable[RecordingEntry]) -> tuple[list[Path], list[str]]:
    """Permanently delete only selected WAV files from validated TX folders.

    Directories, non-WAV files, and anything outside a standard TX_MIC folder
    are never touched. Errors are collected so one locked file does not prevent
    other explicitly selected recordings from being processed.
    """
    deleted: list[Path] = []
    errors: list[str] = []
    seen: set[str] = set()
    for entry in entries:
        label = getattr(getattr(entry, "path", None), "name", "<unknown>")
        try:
            path = _validated_mutation_path(entry)
            key = os.path.normcase(str(path.resolve(strict=True)))
            if key in seen:
                continue
            seen.add(key)
            path.unlink()
            deleted.append(path)
        except (OSError, ValueError, TypeError) as exc:
            errors.append(f"{label}: {exc}")
    return deleted, errors

def copy_recordings(
    entries: Iterable[RecordingEntry],
    destination: Path,
    *,
    progress: Callable[[int, int, str], None] | None = None,
    cancel: Event | None = None,
) -> tuple[list[Path], list[str]]:
    """Copy selected WAV files safely; preserve dates and never overwrite.

    Each file is first written to a ``.part`` file, flushed, and length-checked
    before being renamed into place. A failed or cancelled copy leaves no
    misleading final WAV file.
    """
    selected = list(entries)
    total = sum(entry.size for entry in selected)
    completed = 0
    copied: list[Path] = []
    errors: list[str] = []
    destination.mkdir(parents=True, exist_ok=True)

    for entry in selected:
        if cancel is not None and cancel.is_set():
            break
        source = entry.path
        date_folder = (entry.recorded_at or entry.modified_at).strftime("%Y-%m-%d")
        if not date_folder or date_folder.startswith("0001-"):
            date_folder = "Undated"
        target_dir = destination / date_folder
        target_dir.mkdir(parents=True, exist_ok=True)
        target = _unique_destination(target_dir / source.name)
        part = target.with_name(target.name + ".part")
        written = 0
        try:
            with source.open("rb") as src, part.open("wb") as dst:
                while True:
                    if cancel is not None and cancel.is_set():
                        raise InterruptedError("copy cancelled")
                    chunk = src.read(1024 * 1024)
                    if not chunk:
                        break
                    dst.write(chunk)
                    written += len(chunk)
                    if progress:
                        progress(completed + written, total, source.name)
                dst.flush()
                os.fsync(dst.fileno())
            if written != entry.size or part.stat().st_size != entry.size:
                raise OSError(
                    f"size verification failed: copied {written} of {entry.size} bytes"
                )
            shutil.copystat(source, part, follow_symlinks=True)
            part.replace(target)
            copied.append(target)
            completed += entry.size
            if progress:
                progress(completed, total, source.name)
        except InterruptedError:
            try:
                part.unlink(missing_ok=True)
            except OSError:
                pass
            break
        except OSError as exc:
            try:
                part.unlink(missing_ok=True)
            except OSError:
                pass
            errors.append(f"{source.name}: {exc}")
            completed += entry.size
            if progress:
                progress(completed, total, source.name)

    return copied, errors
