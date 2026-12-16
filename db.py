"""SQLite connection, schema initialization, and legacy schema migration."""

from __future__ import annotations

import sqlite3
import sys
from datetime import datetime
from pathlib import Path

APP_NAME = "EventTracker"


def default_db_path() -> Path:
    """Return the cross-platform per-user SQLite database path."""
    if sys.platform.startswith("win"):
        base = Path.home() / "AppData" / "Local" / APP_NAME
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        base = Path.home() / ".local" / "share" / "event-tracker"
    base.mkdir(parents=True, exist_ok=True)
    return base / "event_tracker.db"


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection with foreign keys enabled and ensure schema."""
    path = db_path if db_path is not None else default_db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    ensure_schema(conn)
    return conn


def _table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone()
    return row is not None


def _table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    if not _table_exists(conn, table):
        return set()
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return {r["name"] for r in rows}


def ensure_schema(conn: sqlite3.Connection) -> None:
    """Create or migrate the database schema as needed."""
    if not _table_exists(conn, "events") and not _table_exists(conn, "main_categories"):
        _create_new_schema(conn)
        conn.commit()
        return

    cols = _table_columns(conn, "events")
    if "main_category_id" in cols and _table_exists(conn, "main_categories"):
        _ensure_support_tables(conn)
        conn.commit()
        return

    if "main_category" in cols or "category" in cols or _table_exists(conn, "categories"):
        _migrate_from_text_schema(conn)
        conn.commit()
        return

    _create_new_schema(conn)
    conn.commit()


def _create_new_schema(conn: sqlite3.Connection) -> None:
    _ensure_support_tables(conn)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            main_category_id INTEGER NOT NULL,
            sub_category_id INTEGER NULL,
            event_date TEXT NOT NULL,
            event_time TEXT NOT NULL,
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY(main_category_id) REFERENCES main_categories(id) ON DELETE RESTRICT,
            FOREIGN KEY(sub_category_id) REFERENCES sub_categories(id) ON DELETE RESTRICT
        )
        """
    )


def _ensure_support_tables(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS main_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE COLLATE NOCASE
        )
        """
    )
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS sub_categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            main_category_id INTEGER NOT NULL,
            name TEXT NOT NULL COLLATE NOCASE,
            UNIQUE(main_category_id, name),
            FOREIGN KEY(main_category_id) REFERENCES main_categories(id) ON DELETE RESTRICT
        )
        """
    )


def _get_or_create_main(conn: sqlite3.Connection, name: str) -> int:
    name = name.strip()
    row = conn.execute(
        "SELECT id FROM main_categories WHERE name = ? COLLATE NOCASE", (name,)
    ).fetchone()
    if row:
        return int(row["id"])
    cur = conn.execute("INSERT INTO main_categories (name) VALUES (?)", (name,))
    return int(cur.lastrowid)


def _get_or_create_sub(conn: sqlite3.Connection, main_id: int, name: str) -> int:
    name = name.strip()
    row = conn.execute(
        "SELECT id FROM sub_categories WHERE main_category_id = ? AND name = ? COLLATE NOCASE",
        (main_id, name),
    ).fetchone()
    if row:
        return int(row["id"])
    cur = conn.execute(
        "INSERT INTO sub_categories (main_category_id, name) VALUES (?, ?)",
        (main_id, name),
    )
    return int(cur.lastrowid)


def _migrate_from_text_schema(conn: sqlite3.Connection) -> None:
    """Migrate legacy text-category tables to relational category IDs."""
    old_events: list[dict] = []
    cols = _table_columns(conn, "events")
    if _table_exists(conn, "events"):
        if "main_category" in cols:
            rows = conn.execute(
                "SELECT id, main_category, sub_category, event_date, event_time, notes, created_at FROM events"
            ).fetchall()
            for r in rows:
                old_events.append({
                    "id": r["id"],
                    "main": r["main_category"] or "Other",
                    "sub": r["sub_category"] or "",
                    "event_date": r["event_date"],
                    "event_time": r["event_time"],
                    "notes": r["notes"] or "",
                    "created_at": r["created_at"] or datetime.now().isoformat(timespec="seconds"),
                })
        elif "category" in cols:
            rows = conn.execute(
                "SELECT id, category, event_date, event_time, notes, created_at FROM events"
            ).fetchall()
            for r in rows:
                old_events.append({
                    "id": r["id"],
                    "main": r["category"] or "Other",
                    "sub": "",
                    "event_date": r["event_date"],
                    "event_time": r["event_time"],
                    "notes": r["notes"] or "",
                    "created_at": r["created_at"] or datetime.now().isoformat(timespec="seconds"),
                })

    old_mains: list[str] = []
    if _table_exists(conn, "categories"):
        old_mains = [r["name"] for r in conn.execute("SELECT name FROM categories").fetchall()]
    old_subs: list[tuple[str, str]] = []
    if _table_exists(conn, "subcategories"):
        scols = _table_columns(conn, "subcategories")
        if "main_category" in scols:
            old_subs = [
                (r["main_category"], r["name"])
                for r in conn.execute("SELECT main_category, name FROM subcategories").fetchall()
            ]

    for t in ("events", "categories", "subcategories"):
        if _table_exists(conn, t):
            conn.execute(f"ALTER TABLE {t} RENAME TO {t}_old")

    _create_new_schema(conn)

    for name in old_mains:
        if name and name.strip():
            _get_or_create_main(conn, name.strip())
    for main_name, sub_name in old_subs:
        if main_name and main_name.strip() and sub_name and sub_name.strip():
            main_id = _get_or_create_main(conn, main_name.strip())
            _get_or_create_sub(conn, main_id, sub_name.strip())

    for ev in old_events:
        main_id = _get_or_create_main(conn, ev["main"])
        sub_id = _get_or_create_sub(conn, main_id, ev["sub"].strip()) if ev["sub"].strip() else None
        conn.execute(
            """
            INSERT INTO events (id, main_category_id, sub_category_id, event_date, event_time, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (ev["id"], main_id, sub_id, ev["event_date"], ev["event_time"], ev["notes"], ev["created_at"]),
        )

    for t in ("events_old", "categories_old", "subcategories_old"):
        if _table_exists(conn, t):
            conn.execute(f"DROP TABLE {t}")
