# Event Tracker

A small multiplatform desktop app for tracking events like **concerts**, **headaches**, or any custom category. It lets you record when something happened, browse history in a category tree, and see stats like total count and frequency.

Built with **Python + Qt Quick (QML, Material style) via PySide6** and stores data locally in a SQLite database. Works on **Linux** and **Windows**.

## Features

- Modern Material-styled UI with icon buttons (Lucide icons)
- **Add / edit events in a dialog** (no inline form)
  - Pick an existing **main category** and optional **sub-category**
  - Date/time/notes fields
- **Category manager dialog** (separate)
  - Add, rename, delete main categories and sub-categories
- **Categories stored in separate tables with IDs** (`main_categories`, `sub_categories`)
  - Events reference category IDs, so renaming a category updates everywhere automatically
- **Tree view** organized by main category → sub-category → event entries
  - Per-category and per-sub-category **Times** and **Frequency (avg days)**
  - Expand/collapse + expand all / collapse all
- Filter by main/sub category and search notes/category
- Stats for the current filter (count, frequency, date span)
- Local SQLite storage (per-user data directory)
- Automatic migration from the previous text-category schema

## Requirements

- [uv](https://docs.astral.sh/uv/)
- Python 3.10+ (uv can manage this for you)

## Run

`uv` will create/manage the virtual environment and install dependencies automatically.

### Linux / macOS

```bash
cd /path/to/event_tracker
uv run python main.py
```

### Windows (PowerShell)

```powershell
cd \path\to\event_tracker
uv run python main.py
```

To sync dependencies without running:

```bash
uv sync
```

## Data location

Events are stored in a local SQLite database:

- **Linux:** `~/.local/share/event-tracker/event_tracker.db`
- **Windows:** `%LOCALAPPDATA%\EventTracker\event_tracker.db`
- **macOS:** `~/Library/Application Support/EventTracker/event_tracker.db`

The app starts with **no categories out of the box**. Create your own in the category manager (gear icon). You can back up or move the app by copying the database file.

## Project structure

```
event_tracker/
├── main.py          # Python backend (SQLite + Qt model/slots)
├── Main.qml         # QML UI (Material design)
├── icons/           # Lucide SVG icons used by the UI
├── pyproject.toml   # uv/project dependencies
├── uv.lock          # locked dependencies
└── README.md
```

## Notes

- Date format: `YYYY-MM-DD` (e.g. `2026-12-16`)
- Time is optional (date-only by default). When provided, use `HH:MM` 24-hour (e.g. `14:30`)
- Frequency is calculated as the average number of days between recorded occurrence dates for the current filter/group.
- Category delete is blocked when events reference that category (to keep data consistent).
