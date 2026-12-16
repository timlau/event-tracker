"""Theme support: follows Omarchy's current theme live, or falls back to Tokyo Night."""

from __future__ import annotations

import math
import re
from pathlib import Path

from PySide6.QtCore import (
    QFileSystemWatcher,
    QObject,
    QTimer,
    Property,
    Signal,
)
from PySide6.QtGui import QColor

# Tokyo Night palette (matches Omarchy's stock tokyo-night theme)
TOKYO_NIGHT_COLORS: dict[str, str] = {
    "accent": "#7aa2f7",
    "selection": "#292e42",
    "muted": "#414868",
    "background": "#1a1b26",
    "dark_background": "#13141c",
    "darker_background": "#0e0e14",
    "lighter_background": "#24283b",
    "foreground": "#a9b1d6",
    "dark_foreground": "#565f89",
    "light_foreground": "#b4bee6",
    "bright_foreground": "#c0caf5",
    "red": "#f7768e",
    "yellow": "#e0af68",
    "orange": "#eb927b",
    "green": "#9ece6a",
    "cyan": "#449dab",
    "blue": "#7aa2f7",
    "magenta": "#ad8ee6",
    "brown": "#75493d",
    "bright_red": "#ff7a93",
    "bright_yellow": "#ff9e64",
    "bright_green": "#b9f27c",
    "bright_cyan": "#0db9d7",
    "bright_blue": "#7da6ff",
    "bright_magenta": "#bb9af7",
}

_ENTRY_RE = re.compile(
    r"""^\s*([A-Za-z0-9_-]+)\s*=\s*(["']?)(#[0-9a-fA-F]{6}|light|dark)\2\s*(#.*)?$"""
)

# Alias cascade mirroring omarchy-theme-color
_ALIASES: tuple[tuple[str, ...], ...] = (
    ("background", "bg", "color0"),
    ("dark_background", "dark_bg"),
    ("darker_background", "darker_bg"),
    ("lighter_background", "lighter_bg"),
    ("foreground", "fg", "color7"),
    ("dark_foreground", "dark_fg", "color8"),
    ("light_foreground", "light_fg", "color7"),
    ("bright_foreground", "bright_fg", "color15"),
    ("red", "color1"),
    ("green", "color2"),
    ("yellow", "color3"),
    ("blue", "color4"),
    ("magenta", "color5", "purple"),
    ("cyan", "color6"),
    ("bright_red", "color9"),
    ("bright_green", "color10"),
    ("bright_yellow", "color11"),
    ("bright_blue", "color12"),
    ("bright_magenta", "color13", "bright_purple"),
    ("bright_cyan", "color14"),
    ("muted", "color8", "dark_foreground"),
    ("selection", "selection_background", "color8", "background"),
    ("orange", "yellow"),
    ("accent", "blue", "color4"),
)


def _mix_color(c1: QColor, c2: QColor, amount: float) -> QColor:
    t = max(0.0, min(1.0, amount))
    r = round(c1.red() * (1.0 - t) + c2.red() * t)
    g = round(c1.green() * (1.0 - t) + c2.green() * t)
    b = round(c1.blue() * (1.0 - t) + c2.blue() * t)
    return QColor(r, g, b)


def _luminance(c: QColor) -> float:
    def linear(v: float) -> float:
        return v / 12.92 if v <= 0.04045 else math.pow((v + 0.055) / 1.055, 2.4)

    return 0.2126 * linear(c.redF()) + 0.7152 * linear(c.greenF()) + 0.0722 * linear(c.blueF())


def _default_omarchy_directories() -> list[Path]:
    home = Path.home()
    return [
        home / ".local" / "state" / "omarchy" / "current",
        home / ".config" / "omarchy" / "current",
    ]


def read_theme_colors(path: Path) -> tuple[dict[str, QColor], bool]:
    """Parse an Omarchy colors.toml file into (colors, is_light)."""
    if not path.is_file():
        return {}, False

    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}, False

    colors: dict[str, QColor] = {}
    modes: dict[str, str] = {}

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = _ENTRY_RE.match(line)
        if not match:
            continue
        key, value = match.group(1), match.group(3)
        if value.startswith("#"):
            c = QColor(value)
            if c.isValid():
                colors[key] = c
        else:
            modes[key] = value.lower()

    if not colors:
        return {}, False

    for names in _ALIASES:
        target = names[0]
        if target not in colors:
            for alias in names[1:]:
                if alias in colors:
                    colors[target] = QColor(colors[alias])
                    break

    mode = modes.get("mode") or modes.get("theme_type") or ""
    if not mode and (path.parent / "light.mode").exists():
        mode = "light"
    if not mode and "background" in colors:
        bg = colors["background"]
        mode = "light" if (bg.red() + bg.green() + bg.blue()) > 382 else "dark"

    return colors, (mode == "light")


class Theme(QObject):
    """Exposes Omarchy's active theme live, falling back to Tokyo Night off Omarchy."""

    changed = Signal()

    def __init__(
        self,
        current_directory: str | Path | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._explicit_dir = Path(current_directory) if current_directory is not None else None
        self._colors: dict[str, QColor] = {}
        self._light = False
        self._is_omarchy = False

        self._watcher = QFileSystemWatcher(self)
        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(80)
        self._watcher.directoryChanged.connect(self._debounce.start)
        self._watcher.fileChanged.connect(self._debounce.start)
        self._debounce.timeout.connect(self.reload)

        self.reload()

    def _active_directory(self) -> Path:
        if self._explicit_dir is not None:
            return self._explicit_dir
        candidates = _default_omarchy_directories()
        for d in candidates:
            if (d / "theme" / "colors.toml").is_file():
                return d
        return candidates[0]

    def _watch_directory(self, directory: Path) -> None:
        existing = self._watcher.files() + self._watcher.directories()
        if existing:
            self._watcher.removePaths(existing)

        # Watch nearest existing ancestor too so theme switches replacing symlinks
        # or later Omarchy installs still fire without restarting the app.
        ancestor = directory
        while not ancestor.exists() and ancestor != ancestor.parent:
            ancestor = ancestor.parent

        candidates = [
            ancestor,
            ancestor.parent,
            directory,
            directory / "theme",
            directory / "theme" / "colors.toml",
        ]
        if self._explicit_dir is None:
            legacy = Path.home() / ".config" / "omarchy" / "current"
            if legacy != directory:
                candidates.extend([legacy, legacy / "theme", legacy / "theme" / "colors.toml"])

        seen: set[str] = set()
        for p in candidates:
            s = str(p)
            if s not in seen and p.exists():
                seen.add(s)
                self._watcher.addPath(s)

    def reload(self) -> None:
        directory = self._active_directory()
        self._watch_directory(directory)

        parsed_colors, light = read_theme_colors(directory / "theme" / "colors.toml")
        is_omarchy = bool(parsed_colors)

        resolved: dict[str, QColor] = {k: QColor(v) for k, v in TOKYO_NIGHT_COLORS.items()}
        if is_omarchy:
            resolved.update(parsed_colors)
            # Ensure derived surface/text fallbacks fit the Omarchy theme mode even if omitted
            bg = resolved["background"]
            fg = resolved["foreground"]
            if "lighter_background" not in parsed_colors:
                resolved["lighter_background"] = (
                    QColor(bg) if light else _mix_color(bg, QColor("#ffffff"), 0.07)
                )
            if "dark_background" not in parsed_colors:
                resolved["dark_background"] = (
                    _mix_color(bg, QColor("#000000"), 0.05)
                    if light
                    else _mix_color(bg, QColor("#000000"), 0.25)
                )
            if "bright_foreground" not in parsed_colors:
                resolved["bright_foreground"] = QColor(fg)
            if "dark_foreground" not in parsed_colors:
                resolved["dark_foreground"] = _mix_color(fg, bg, 0.35)
        else:
            light = False

        if resolved != self._colors or light != self._light or is_omarchy != self._is_omarchy:
            self._colors = resolved
            self._light = light
            self._is_omarchy = is_omarchy
            self.changed.emit()

    def _color(self, key: str, fallback: str = "foreground") -> QColor:
        if key in self._colors:
            return QColor(self._colors[key])
        if fallback in self._colors:
            return QColor(self._colors[fallback])
        return QColor(TOKYO_NIGHT_COLORS.get(key, TOKYO_NIGHT_COLORS["foreground"]))

    @Property(bool, notify=changed)
    def isOmarchy(self) -> bool:
        return self._is_omarchy

    @Property(bool, notify=changed)
    def light(self) -> bool:
        return self._light

    @Property(QColor, notify=changed)
    def accent(self) -> QColor:
        return self._color("accent")

    @Property(QColor, notify=changed)
    def accentForeground(self) -> QColor:
        return QColor("#000000") if _luminance(self.accent) > 0.179 else QColor("#ffffff")

    @Property(QColor, notify=changed)
    def background(self) -> QColor:
        return self._color("background")

    @Property(QColor, notify=changed)
    def foreground(self) -> QColor:
        return self._color("foreground")

    @Property("QVariantMap", notify=changed)
    def colors(self) -> dict[str, QColor]:
        return {k: QColor(v) for k, v in self._colors.items()}

    # --- Semantic UI colors derived consistently for light and dark themes ---

    @Property(QColor, notify=changed)
    def windowBackground(self) -> QColor:
        bg = self.background
        if self._light:
            dark_bg = self._color("dark_background", "background")
            if dark_bg == bg:
                return _mix_color(bg, QColor("#000000"), 0.05)
            return dark_bg
        return bg

    @Property(QColor, notify=changed)
    def surfaceBackground(self) -> QColor:
        bg = self.background
        if self._light:
            return bg
        lighter = self._color("lighter_background", "background")
        if lighter == bg:
            return _mix_color(bg, QColor("#ffffff"), 0.07)
        return lighter

    @Property(QColor, notify=changed)
    def subSurfaceBackground(self) -> QColor:
        return _mix_color(self.surfaceBackground, self.foreground, 0.055)

    @Property(QColor, notify=changed)
    def mainRowBackground(self) -> QColor:
        return _mix_color(self.surfaceBackground, self.accent, 0.13)

    @Property(QColor, notify=changed)
    def mainRowBorder(self) -> QColor:
        return _mix_color(self.surfaceBackground, self.accent, 0.36)

    @Property(QColor, notify=changed)
    def borderColor(self) -> QColor:
        return _mix_color(self.surfaceBackground, self.foreground, 0.14)

    @Property(QColor, notify=changed)
    def dividerColor(self) -> QColor:
        return _mix_color(self.surfaceBackground, self.foreground, 0.10)

    @Property(QColor, notify=changed)
    def textPrimary(self) -> QColor:
        return self._color("bright_foreground", "foreground")

    @Property(QColor, notify=changed)
    def textSecondary(self) -> QColor:
        return self.foreground

    @Property(QColor, notify=changed)
    def textMuted(self) -> QColor:
        return _mix_color(self.foreground, self.surfaceBackground, 0.35)

    @Property(QColor, notify=changed)
    def mainCategoryText(self) -> QColor:
        if self._light:
            return _mix_color(self.foreground, self.accent, 0.45)
        return _mix_color(self.textPrimary, self.accent, 0.32)

    @Property(QColor, notify=changed)
    def accentTint(self) -> QColor:
        return _mix_color(self.surfaceBackground, self.accent, 0.18)

    @Property(QColor, notify=changed)
    def dangerColor(self) -> QColor:
        return self._color("red")

    @Property(QColor, notify=changed)
    def infoColor(self) -> QColor:
        return self._color("blue", "accent")

    @Property(QColor, notify=changed)
    def successColor(self) -> QColor:
        return self._color("green")
