"""Static Qt import contracts for the GUI preflight."""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_pages_imports_qurl_from_qtcore_and_qpixmap_qdesktopservices_from_qtgui():
    source = ROOT / "dji_mic_hub" / "ui" / "pages.py"
    tree = ast.parse(source.read_text(encoding="utf-8-sig"))
    imports = {}
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("PySide6"):
            imports.setdefault(node.module, set()).update(
                alias.asname or alias.name for alias in node.names
            )

    assert "QUrl" in imports.get("PySide6.QtCore", set()), (
        "QUrl must be imported from PySide6.QtCore"
    )
    assert "QUrl" not in imports.get("PySide6.QtGui", set()), (
        "QUrl is not exported by PySide6.QtGui"
    )
    assert {"QDesktopServices", "QPixmap"}.issubset(
        imports.get("PySide6.QtGui", set())
    ), "pages.py uses both QDesktopServices and QPixmap, so it must import both from QtGui"
