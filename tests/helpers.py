"""Shared test setup and offscreen Qt helpers."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Material")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QEventLoop, QTimer  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402

APP = QGuiApplication.instance() or QGuiApplication(["event_tracker_tests"])
QQuickStyle.setStyle("Material")


def wait_until(predicate, timeout_ms: int = 2000) -> bool:
    """Process Qt events until predicate() returns truthy or timeout_ms elapses."""
    if predicate():
        return True
    loop = QEventLoop()
    timer = QTimer()
    timer.setInterval(20)
    timed_out = False

    def check() -> None:
        if predicate():
            loop.quit()

    def on_timeout() -> None:
        nonlocal timed_out
        timed_out = True
        loop.quit()

    timer.timeout.connect(check)
    QTimer.singleShot(timeout_ms, on_timeout)
    timer.start()
    loop.exec()
    timer.stop()
    return not timed_out and bool(predicate())


def model_rows(model) -> list[dict]:
    """Read all rows from a QAbstractListModel into plain dicts keyed by role name."""
    role_names = {role: bytes(name).decode("utf-8") for role, name in model.roleNames().items()}
    rows = []
    for r in range(model.rowCount()):
        idx = model.index(r, 0)
        rows.append({name: model.data(idx, role) for role, name in role_names.items()})
    return rows
