#!/usr/bin/env python3
"""
Event Tracker - multiplatform event tracker (Linux/Windows/macOS).

Run:
    uv run python main.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine

from backend import Backend
from theme import Theme


def main() -> int:
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Material")

    app = QGuiApplication(sys.argv)
    app.setOrganizationName("EventTracker")
    app.setApplicationName("Event Tracker")
    app.setDesktopFileName("event-tracker")

    app_dir = Path(__file__).resolve().parent
    app.setWindowIcon(QIcon(str(app_dir / "icons" / "event-tracker.svg")))

    backend = Backend()
    theme = Theme()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("backend", backend)
    engine.rootContext().setContextProperty("theme", theme)
    engine.rootContext().setContextProperty("appDir", str(app_dir))

    engine.load(QUrl.fromLocalFile(str(app_dir / "Main.qml")))
    if not engine.rootObjects():
        backend.close()
        return 1

    exit_code = app.exec()
    del engine
    backend.close()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
