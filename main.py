"""Launch DJI Mic Hub."""

from __future__ import annotations

import sys

from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import QApplication

from dji_mic_hub import APP_AUTHOR, APP_NAME, APP_VERSION_DISPLAY, __version__
from dji_mic_hub.resources import asset_path
from dji_mic_hub.ui.main_window import MainWindow


def main() -> int:
    app = QApplication(sys.argv)
    # Fusion follows the supplied palette/QSS consistently on Windows; the
    # native Windows style can otherwise paint scroll-area viewports white.
    app.setStyle("Fusion")
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(f"{APP_NAME} {APP_VERSION_DISPLAY}")
    app.setApplicationVersion(__version__)
    app.setOrganizationName(APP_AUTHOR)
    app.setWindowIcon(QIcon(str(asset_path("dji_mic_hub.png"))))
    app.setFont(QFont("Segoe UI", 10))

    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
