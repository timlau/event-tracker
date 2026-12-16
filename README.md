# Event Tracker

A small multiplatform desktop app for tracking events like **concerts**, **headaches**, or any custom category. It lets you record when something happened, browse history in a category tree, and see counts and frequency per category.

Built with **Python + Qt Quick (QML, Material style) via PySide6** and stores data locally in a SQLite database. Works on **Linux** (including live **Omarchy** theming with a **Tokyo Night** fallback), **Windows**, and **macOS**.

## Features

- Material-styled UI following Omarchy's active theme live (falling back to Tokyo Night when not running on Omarchy)
- **Add / edit events in a dialog**
  - Pick an existing **main category** and optional **sub-category**
  - Date/time/notes fields with a quick "set to now" button
- **Tree-based category manager dialog**
  - View main categories and sub-categories in a collapsible tree with event counts
  - Add main categories, add sub-categories via `+`, rename inline via `pencil`, and delete unused categories via `trash`
- **Categories stored in separate tables with IDs** (`main_categories`, `sub_categories`)
  - Events reference category IDs, so renaming a category updates everywhere automatically
- **Event tree view** organized by main category → sub-category → event entries
  - Per-category and per-sub-category **Times** and **Frequency (avg days)**
  - Expand/collapse + expand all / collapse all
- Filter by main/sub category and search notes/category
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

## Tests

```bash
uv run python -m unittest discover -s tests -v
```

## Data location

Events are stored in a local SQLite database:

- **Linux:** `~/.local/share/event-tracker/event_tracker.db`
- **Windows:** `%LOCALAPPDATA%\EventTracker\event_tracker.db`
- **macOS:** `~/Library/Application Support/EventTracker/event_tracker.db`

The app starts with **no categories out of the box**. Create your own in the category manager (gear icon). You can back up or move the app by copying the database file.

## Project structure

```text
event_tracker/
├── main.py          # Application entrypoint
├── backend.py       # QML backend (CRUD, filters, tree building)
├── db.py            # SQLite connection, schema, and migration
├── models.py        # Qt list/tree models
├── theme.py         # Omarchy live theme watcher + Tokyo Night fallback
├── Main.qml         # Main window UI (Material style)
├── qml/             # Reusable QML dialogs
├── icons/           # SVG icons used by the UI
├── tests/           # Unit & offscreen QML tests
├── pyproject.toml   # uv/project dependencies
├── uv.lock          # locked dependencies
└── README.md
```

## Notes

- Date format: `YYYY-MM-DD` (e.g. `2026-12-16`)
- Time is optional (date-only by default). When provided, use `HH:MM` 24-hour (e.g. `14:30`)
- Frequency is calculated as the average number of days between recorded occurrence dates for the current filter/group.
- Category delete is blocked when events reference that category (to keep data consistent).
