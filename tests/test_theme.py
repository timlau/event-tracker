"""Tests for Omarchy theme detection, live reload, Tokyo Night fallback, and QML integration."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Material")

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QEventLoop, QTimer, QUrl  # noqa: E402
from PySide6.QtGui import QColor, QGuiApplication  # noqa: E402
from PySide6.QtQml import QQmlApplicationEngine  # noqa: E402
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402

import main as app_main  # noqa: E402
from theme import TOKYO_NIGHT_COLORS, Theme, read_theme_colors  # noqa: E402

_APP = QGuiApplication.instance() or QGuiApplication(["test_theme"])
QQuickStyle.setStyle("Material")


def _process_events_until(predicate, timeout_ms: int = 2000) -> bool:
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
    if not predicate():
        loop.exec()
    timer.stop()
    return not timed_out and predicate()


class ThemeTests(unittest.TestCase):
    def test_tokyo_night_fallback_when_not_on_omarchy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing_dir = Path(tmp) / "nonexistent_omarchy" / "current"
            theme = Theme(current_directory=missing_dir)

            self.assertFalse(theme.isOmarchy)
            self.assertFalse(theme.light)
            self.assertEqual(theme.accent, QColor(TOKYO_NIGHT_COLORS["accent"]))
            self.assertEqual(theme.background, QColor(TOKYO_NIGHT_COLORS["background"]))
            self.assertEqual(theme.foreground, QColor(TOKYO_NIGHT_COLORS["foreground"]))
            self.assertEqual(theme.windowBackground, QColor(TOKYO_NIGHT_COLORS["background"]))
            self.assertEqual(theme.surfaceBackground, QColor(TOKYO_NIGHT_COLORS["lighter_background"]))
            self.assertEqual(theme.accentForeground, QColor("#000000"))

    def test_omarchy_light_theme_parsing_and_contrast(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            current_dir = Path(tmp) / "current"
            theme_dir = current_dir / "theme"
            theme_dir.mkdir(parents=True)
            (theme_dir / "colors.toml").write_text(
                'mode = "light"\n'
                'accent = "#1e66f5" # Catppuccin blue\n'
                'background = "#eff1f5"\n'
                'dark_background = "#e3e4e8"\n'
                'foreground = "#4c4f69"\n'
                'bright_foreground = "#4c4f69"\n'
                'red = "#d20f39"\n',
                encoding="utf-8",
            )

            theme = Theme(current_directory=current_dir)
            self.assertTrue(theme.isOmarchy)
            self.assertTrue(theme.light)
            self.assertEqual(theme.accent, QColor("#1e66f5"))
            self.assertEqual(theme.accentForeground, QColor("#ffffff"))
            self.assertEqual(theme.windowBackground, QColor("#e3e4e8"))
            self.assertEqual(theme.surfaceBackground, QColor("#eff1f5"))
            self.assertEqual(theme.dangerColor, QColor("#d20f39"))

    def test_bare_values_legacy_aliases_and_light_mode_marker(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            theme_dir = Path(tmp) / "theme"
            theme_dir.mkdir(parents=True)
            colors_file = theme_dir / "colors.toml"
            colors_file.write_text(
                "bg = #fafafa # bare value\n"
                "fg = #222222\n"
                "color4 = #0055ff\n"
                "color1 = #cc0000\n",
                encoding="utf-8",
            )
            (theme_dir / "light.mode").write_text("", encoding="utf-8")

            colors, is_light = read_theme_colors(colors_file)
            self.assertTrue(is_light)
            self.assertEqual(colors["background"], QColor("#fafafa"))
            self.assertEqual(colors["foreground"], QColor("#222222"))
            self.assertEqual(colors["accent"], QColor("#0055ff"))
            self.assertEqual(colors["red"], QColor("#cc0000"))

    def test_live_reload_from_fallback_to_omarchy_and_back(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            current_dir = Path(tmp) / "omarchy" / "current"
            theme = Theme(current_directory=current_dir)
            self.assertFalse(theme.isOmarchy)
            self.assertEqual(theme.accent, QColor(TOKYO_NIGHT_COLORS["accent"]))

            changes: list[bool] = []
            theme.changed.connect(lambda: changes.append(theme.isOmarchy))

            theme_dir = current_dir / "theme"
            theme_dir.mkdir(parents=True)
            colors_file = theme_dir / "colors.toml"
            colors_file.write_text(
                'mode = "dark"\n'
                'accent = "#82fb9c"\n'
                'background = "#0b0c16"\n'
                'foreground = "#d6e2ee"\n',
                encoding="utf-8",
            )

            ok = _process_events_until(lambda: theme.isOmarchy and theme.accent == QColor("#82fb9c"))
            self.assertTrue(ok, "Theme did not reload when Omarchy colors.toml was created")
            self.assertEqual(theme.accentForeground, QColor("#000000"))

            colors_file.unlink()
            ok_back = _process_events_until(
                lambda: (not theme.isOmarchy) and theme.accent == QColor(TOKYO_NIGHT_COLORS["accent"])
            )
            self.assertTrue(ok_back, "Theme did not fall back to Tokyo Night after colors.toml removal")

    def test_qml_window_loads_and_tracks_theme_without_warnings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            db_path = tmp_path / "test_events.db"
            current_dir = tmp_path / "omarchy" / "current"

            orig_db_path = app_main._db_path
            app_main._db_path = lambda: db_path
            try:
                backend = app_main.Backend()
                cat_id = backend.addMainCategory("Concerts")
                sub_id = backend.addSubCategory(cat_id, "Indie")
                backend.addEvent(cat_id, sub_id, "2026-12-10", "20:30", "Great show")

                theme = Theme(current_directory=current_dir)
                engine = QQmlApplicationEngine()
                warnings: list[str] = []
                engine.warnings.connect(lambda errs: warnings.extend(e.toString() for e in errs))
                engine.rootContext().setContextProperty("backend", backend)
                engine.rootContext().setContextProperty("theme", theme)
                engine.rootContext().setContextProperty("appDir", str(ROOT))
                engine.load(QUrl.fromLocalFile(str(ROOT / "Main.qml")))

                roots = engine.rootObjects()
                self.assertEqual(len(roots), 1)
                self.assertEqual(warnings, [], f"Unexpected QML warnings: {warnings}")

                window = roots[0]
                self.assertEqual(window.property("color"), QColor(TOKYO_NIGHT_COLORS["background"]))

                # Switch live to an Omarchy light theme
                theme_dir = current_dir / "theme"
                theme_dir.mkdir(parents=True)
                (theme_dir / "colors.toml").write_text(
                    'mode = "light"\n'
                    'accent = "#1e66f5"\n'
                    'background = "#eff1f5"\n'
                    'dark_background = "#e3e4e8"\n'
                    'foreground = "#4c4f69"\n',
                    encoding="utf-8",
                )
                ok = _process_events_until(
                    lambda: window.property("color") == QColor("#e3e4e8")
                )
                self.assertTrue(ok, "QML ApplicationWindow color did not update on live theme switch")
                self.assertEqual(warnings, [], f"Unexpected QML warnings: {warnings}")

                window.close()
                del window
                del engine
                _APP.processEvents()
                backend.close()
            finally:
                app_main._db_path = orig_db_path


if __name__ == "__main__":
    unittest.main()
