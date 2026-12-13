"""Platform-specific writable paths used by DJI Mic Hub."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Mapping


def application_log_path(
    app_name: str = "DJI Mic Hub",
    *,
    platform_name: str | None = None,
    environ: Mapping[str, str] | None = None,
    home: Path | None = None,
) -> Path:
    """Return the platform-appropriate application log file path.

    Windows keeps its existing LOCALAPPDATA layout. Linux follows XDG_STATE_HOME
    and defaults to ``~/.local/state/dji-mic-hub``.
    """
    host = os.name if platform_name is None else platform_name
    env = os.environ if environ is None else environ
    home_path = Path.home() if home is None else Path(home)

    if host == "nt":
        root = Path(env.get("LOCALAPPDATA") or (home_path / "AppData" / "Local"))
        return root / app_name / "logs" / "app.log"

    state_root = Path(env.get("XDG_STATE_HOME") or (home_path / ".local" / "state"))
    app_slug = "dji-mic-hub" if app_name == "DJI Mic Hub" else app_name.lower().replace(" ", "-")
    return state_root / app_slug / "logs" / "app.log"
