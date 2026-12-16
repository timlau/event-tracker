#!/usr/bin/env python3
"""
Event Tracker - multiplatform event tracker (Linux/Windows).
Tracks things like concerts, headaches, and any custom events.

Run:
    uv run python main.py
"""

from __future__ import annotations

import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import (
    QAbstractListModel,
    QByteArray,
    QModelIndex,
    QObject,
    QPersistentModelIndex,
    Qt,
    QUrl,
    Slot,
    Signal,
    Property,
)
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine

APP_NAME = "EventTracker"
# No default categories out of the box.
DEFAULT_CATEGORIES: dict[str, list[str]] = {}


def _data_dir() -> Path:
    # Cross-platform per-user data directory
    if sys.platform.startswith("win"):
        base = Path.home() / "AppData" / "Local" / APP_NAME
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        base = Path.home() / ".local" / "share" / "event-tracker"
    base.mkdir(parents=True, exist_ok=True)
    return base


def _db_path() -> Path:
    return _data_dir() / "event_tracker.db"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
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


def _ensure_schema(conn: sqlite3.Connection) -> None:
    # Fresh DB (no events table yet) -> create new schema directly
    if not _table_exists(conn, "events") and not _table_exists(conn, "main_categories"):
        _create_new_schema(conn)
        _seed_defaults(conn)
        conn.commit()
        return

    cols = _table_columns(conn, "events")

    # Already migrated schema
    if "main_category_id" in cols and _table_exists(conn, "main_categories"):
        _ensure_support_tables(conn)
        _seed_defaults(conn)
        conn.commit()
        return

    # Old schema (text categories) -> migrate
    if "main_category" in cols or "category" in cols or _table_exists(conn, "categories"):
        _migrate_from_text_schema(conn)
        _seed_defaults(conn)
        conn.commit()
        return

    # Fallback: create new schema
    _create_new_schema(conn)
    _seed_defaults(conn)
    conn.commit()


def _create_new_schema(conn: sqlite3.Connection) -> None:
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
    # Read old data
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
        # old table had (main_category, name)
        scols = _table_columns(conn, "subcategories")
        if "main_category" in scols:
            old_subs = [(r["main_category"], r["name"]) for r in conn.execute("SELECT main_category, name FROM subcategories").fetchall()]

    # Rename old tables out of the way
    if _table_exists(conn, "events"):
        conn.execute("ALTER TABLE events RENAME TO events_old")
    if _table_exists(conn, "categories"):
        conn.execute("ALTER TABLE categories RENAME TO categories_old")
    if _table_exists(conn, "subcategories"):
        conn.execute("ALTER TABLE subcategories RENAME TO subcategories_old")

    _create_new_schema(conn)

    # Recreate mains/subs
    for name in old_mains:
        if name and name.strip():
            _get_or_create_main(conn, name.strip())
    for main_name, sub_name in old_subs:
        if main_name and main_name.strip() and sub_name and sub_name.strip():
            main_id = _get_or_create_main(conn, main_name.strip())
            _get_or_create_sub(conn, main_id, sub_name.strip())

    # Recreate events
    for ev in old_events:
        main_id = _get_or_create_main(conn, ev["main"])
        sub_id = None
        if ev["sub"].strip():
            sub_id = _get_or_create_sub(conn, main_id, ev["sub"].strip())
        conn.execute(
            """
            INSERT INTO events (id, main_category_id, sub_category_id, event_date, event_time, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (ev["id"], main_id, sub_id, ev["event_date"], ev["event_time"], ev["notes"], ev["created_at"]),
        )

    # Drop old tables
    for t in ("events_old", "categories_old", "subcategories_old"):
        if _table_exists(conn, t):
            conn.execute(f"DROP TABLE {t}")


def _seed_defaults(conn: sqlite3.Connection) -> None:
    for main, subs in DEFAULT_CATEGORIES.items():
        main_id = _get_or_create_main(conn, main)
        for sub in subs:
            _get_or_create_sub(conn, main_id, sub)


def _calc_frequency_text(dates: list[str]) -> str:
    """Average interval in days between unique occurrence dates (sorted YYYY-MM-DD)."""
    unique_dates = sorted(set(dates))
    if len(unique_dates) < 2:
        if len(unique_dates) == 1:
            return "N/A (only 1 day)"
        return "N/A"
    d0 = datetime.strptime(unique_dates[0], "%Y-%m-%d")
    d1 = datetime.strptime(unique_dates[-1], "%Y-%m-%d")
    span_days = (d1 - d0).days
    avg_days = span_days / (len(unique_dates) - 1)
    if avg_days < 1:
        return f"every {avg_days:.2f} days (<1 day)"
    if abs(avg_days - round(avg_days)) < 0.05:
        n = int(round(avg_days))
        return f"every {n} day{'s' if n != 1 else ''}"
    return f"every {avg_days:.1f} days"


class EventTreeModel(QAbstractListModel):
    # Roles for a flattened tree view
    NodeTypeRole = Qt.UserRole + 1
    NodeKeyRole = Qt.UserRole + 2
    LevelRole = Qt.UserRole + 3
    ExpandedRole = Qt.UserRole + 4
    HasChildrenRole = Qt.UserRole + 5
    MainCategoryRole = Qt.UserRole + 6
    SubCategoryRole = Qt.UserRole + 7
    MainCategoryIdRole = Qt.UserRole + 8
    SubCategoryIdRole = Qt.UserRole + 9
    EventIdRole = Qt.UserRole + 10
    EventDateRole = Qt.UserRole + 11
    EventTimeRole = Qt.UserRole + 12
    NotesRole = Qt.UserRole + 13
    CountRole = Qt.UserRole + 14
    FrequencyRole = Qt.UserRole + 15
    LabelRole = Qt.UserRole + 16

    countChanged = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._rows: list[dict] = []

    def rowCount(self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()) -> int:
        if parent.isValid():
            return 0
        return len(self._rows)

    def data(self, index: QModelIndex | QPersistentModelIndex, role: int = Qt.DisplayRole):
        if not index.isValid() or not (0 <= index.row() < len(self._rows)):
            return None
        row = self._rows[index.row()]
        mapping = {
            self.NodeTypeRole: "nodeType",
            self.NodeKeyRole: "nodeKey",
            self.LevelRole: "level",
            self.ExpandedRole: "expanded",
            self.HasChildrenRole: "hasChildren",
            self.MainCategoryRole: "mainCategory",
            self.SubCategoryRole: "subCategory",
            self.MainCategoryIdRole: "mainCategoryId",
            self.SubCategoryIdRole: "subCategoryId",
            self.EventIdRole: "eventId",
            self.EventDateRole: "eventDate",
            self.EventTimeRole: "eventTime",
            self.NotesRole: "notes",
            self.CountRole: "count",
            self.FrequencyRole: "frequency",
            self.LabelRole: "label",
        }
        key = mapping.get(role)
        if key is None:
            return None
        return row.get(key)

    def roleNames(self) -> dict[int, QByteArray]:
        return {
            self.NodeTypeRole: QByteArray(b"nodeType"),
            self.NodeKeyRole: QByteArray(b"nodeKey"),
            self.LevelRole: QByteArray(b"level"),
            self.ExpandedRole: QByteArray(b"expanded"),
            self.HasChildrenRole: QByteArray(b"hasChildren"),
            self.MainCategoryRole: QByteArray(b"mainCategory"),
            self.SubCategoryRole: QByteArray(b"subCategory"),
            self.MainCategoryIdRole: QByteArray(b"mainCategoryId"),
            self.SubCategoryIdRole: QByteArray(b"subCategoryId"),
            self.EventIdRole: QByteArray(b"eventId"),
            self.EventDateRole: QByteArray(b"eventDate"),
            self.EventTimeRole: QByteArray(b"eventTime"),
            self.NotesRole: QByteArray(b"notes"),
            self.CountRole: QByteArray(b"count"),
            self.FrequencyRole: QByteArray(b"frequency"),
            self.LabelRole: QByteArray(b"label"),
        }

    def set_rows(self, rows: list[dict]) -> None:
        self.beginResetModel()
        self._rows = rows
        self.endResetModel()
        self.countChanged.emit()

    @Property(int, notify=countChanged)
    def count(self) -> int:
        return len(self._rows)


class Backend(QObject):
    mainCategoriesChanged = Signal()
    subCategoriesChanged = Signal()
    filterSubCategoriesChanged = Signal()
    statusChanged = Signal()
    filterMainCategoryIdChanged = Signal()
    filterSubCategoryIdChanged = Signal()
    searchTextChanged = Signal()
    summaryChanged = Signal()
    statsChanged = Signal()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._conn = _connect()
        _ensure_schema(self._conn)
        self._model = EventTreeModel(self)
        self._main_categories: list[dict] = []  # [{id,name}]
        self._sub_categories: list[dict] = []    # for selected main in form [{id,name,mainCategoryId}]
        self._filter_sub_categories: list[dict] = []
        self._status = f"Data stored in: {_db_path()}"
        self._filter_main_category_id = 0  # 0 = All
        self._filter_sub_category_id = 0    # 0 = All
        self._search_text = ""
        self._summary = ""
        self._stats = ""
        # Tree expansion state
        self._expanded: set[str] = set()
        self._has_user_toggled = False
        self.refreshMainCategories()
        self.refreshEvents()

    @Property(QObject, constant=True)
    def eventsModel(self) -> EventTreeModel:
        return self._model

    # --- Category data exposed to QML as list of objects ---
    @Property('QVariantList', notify=mainCategoriesChanged)
    def mainCategories(self) -> list[dict]:
        return self._main_categories

    @Property('QVariantList', notify=subCategoriesChanged)
    def subCategories(self) -> list[dict]:
        return self._sub_categories

    @Property('QVariantList', notify=filterSubCategoriesChanged)
    def filterSubCategories(self) -> list[dict]:
        return self._filter_sub_categories

    @Property(str, notify=statusChanged)
    def status(self) -> str:
        return self._status

    @Property(int, notify=filterMainCategoryIdChanged)
    def filterMainCategoryId(self) -> int:
        return self._filter_main_category_id

    @filterMainCategoryId.setter
    def filterMainCategoryId(self, value: int) -> None:
        value = int(value)
        if self._filter_main_category_id != value:
            self._filter_main_category_id = value
            self._filter_sub_category_id = 0
            self.filterMainCategoryIdChanged.emit()
            self.filterSubCategoryIdChanged.emit()
            self._refresh_filter_subcategories()
            self.refreshEvents()

    @Property(int, notify=filterSubCategoryIdChanged)
    def filterSubCategoryId(self) -> int:
        return self._filter_sub_category_id

    @filterSubCategoryId.setter
    def filterSubCategoryId(self, value: int) -> None:
        value = int(value)
        if self._filter_sub_category_id != value:
            self._filter_sub_category_id = value
            self.filterSubCategoryIdChanged.emit()
            self.refreshEvents()

    @Property(str, notify=searchTextChanged)
    def searchText(self) -> str:
        return self._search_text

    @searchText.setter
    def searchText(self, value: str) -> None:
        if self._search_text != value:
            self._search_text = value
            self.searchTextChanged.emit()
            self.refreshEvents()

    @Property(str, notify=summaryChanged)
    def summary(self) -> str:
        return self._summary

    @Property(str, notify=statsChanged)
    def stats(self) -> str:
        return self._stats

    def _set_status(self, msg: str) -> None:
        self._status = msg
        self.statusChanged.emit()

    def _set_summary(self, msg: str) -> None:
        if self._summary != msg:
            self._summary = msg
            self.summaryChanged.emit()

    def _set_stats(self, msg: str) -> None:
        if self._stats != msg:
            self._stats = msg
            self.statsChanged.emit()

    @Slot()
    def refreshMainCategories(self) -> None:
        rows = self._conn.execute(
            "SELECT id, name FROM main_categories ORDER BY name COLLATE NOCASE"
        ).fetchall()
        self._main_categories = [{"id": int(r["id"]), "name": r["name"]} for r in rows]
        self.mainCategoriesChanged.emit()
        self._refresh_filter_subcategories()

    def _refresh_filter_subcategories(self) -> None:
        main_id = self._filter_main_category_id
        if main_id and main_id > 0:
            rows = self._conn.execute(
                """
                SELECT id, name, main_category_id
                FROM sub_categories
                WHERE main_category_id = ?
                ORDER BY name COLLATE NOCASE
                """,
                (main_id,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                """
                SELECT s.id, s.name, s.main_category_id, m.name AS main_name
                FROM sub_categories s
                JOIN main_categories m ON m.id = s.main_category_id
                ORDER BY m.name COLLATE NOCASE, s.name COLLATE NOCASE
                """
            ).fetchall()
        out = []
        for r in rows:
            item = {
                "id": int(r["id"]),
                "name": r["name"],
                "mainCategoryId": int(r["main_category_id"]),
            }
            if "main_name" in r.keys():
                item["mainName"] = r["main_name"]
            out.append(item)
        self._filter_sub_categories = out
        self.filterSubCategoriesChanged.emit()

    @Slot(int)
    def refreshSubCategories(self, main_category_id: int) -> None:
        main_category_id = int(main_category_id)
        if main_category_id <= 0:
            self._sub_categories = []
            self.subCategoriesChanged.emit()
            return
        rows = self._conn.execute(
            """
            SELECT id, name, main_category_id
            FROM sub_categories
            WHERE main_category_id = ?
            ORDER BY name COLLATE NOCASE
            """,
            (main_category_id,),
        ).fetchall()
        self._sub_categories = [
            {"id": int(r["id"]), "name": r["name"], "mainCategoryId": int(r["main_category_id"])}
            for r in rows
        ]
        self.subCategoriesChanged.emit()

    def _query_current_event_rows(self) -> list[dict]:
        query = (
            """
            SELECT e.id, e.main_category_id, e.sub_category_id, e.event_date, e.event_time, e.notes,
                   m.name AS main_name, COALESCE(s.name, '') AS sub_name
            FROM events e
            JOIN main_categories m ON m.id = e.main_category_id
            LEFT JOIN sub_categories s ON s.id = e.sub_category_id
            WHERE 1=1
            """
        )
        params: list[object] = []
        if self._filter_main_category_id > 0:
            query += " AND e.main_category_id = ?"
            params.append(self._filter_main_category_id)
        if self._filter_sub_category_id > 0:
            query += " AND e.sub_category_id = ?"
            params.append(self._filter_sub_category_id)
        search = (self._search_text or "").strip()
        if search:
            query += " AND (e.notes LIKE ? OR m.name LIKE ? OR COALESCE(s.name,'') LIKE ?)"
            like = f"%{search}%"
            params.extend([like, like, like])
        query += " ORDER BY e.event_date DESC, CASE WHEN e.event_time = '' THEN 1 ELSE 0 END ASC, e.event_time DESC, e.id DESC"
        rows = self._conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    @Slot()
    def refreshEvents(self) -> None:
        data = self._query_current_event_rows()
        self._update_summary_and_stats(data)
        self._rebuild_tree(data)

    def _update_summary_and_stats(self, rows: list[dict]) -> None:
        count = len(rows)
        main_id = self._filter_main_category_id
        sub_id = self._filter_sub_category_id

        if count == 0:
            self._set_summary("No events yet")
            self._set_stats("Times: 0  |  Frequency: N/A")
            return

        dates = sorted(r["event_date"] for r in rows)
        first = dates[0]
        last = dates[-1]
        freq_text = _calc_frequency_text(dates)

        label_parts = []
        if main_id > 0:
            m = next((c for c in self._main_categories if c["id"] == main_id), None)
            label_parts.append(m["name"] if m else "Category")
        if sub_id > 0:
            s = next((c for c in self._filter_sub_categories if c["id"] == sub_id), None)
            label_parts.append(s["name"] if s else "Sub")
        label = " / ".join(label_parts) if label_parts else "Total"

        self._set_summary(f"{label}: {count} entr{'ies' if count != 1 else 'y'}")
        self._set_stats(f"Times: {count}  |  Frequency: {freq_text}  |  {first} → {last}")

    def _main_key(self, main_id: int) -> str:
        return f"main:{main_id}"

    def _sub_key(self, main_id: int, sub_id: int) -> str:
        return f"sub:{main_id}:{sub_id}"

    def _rebuild_tree(self, rows: list[dict]) -> None:
        # Group rows by main -> sub
        grouped: dict[int, dict] = {}
        for r in rows:
            main_id = int(r["main_category_id"])
            sub_id = int(r["sub_category_id"]) if r["sub_category_id"] is not None else 0
            main_name = r["main_name"] or "(Uncategorized)"
            sub_name = r["sub_name"] or "(no sub-category)"
            gmain = grouped.setdefault(main_id, {"name": main_name, "subs": {}})
            gsub = gmain["subs"].setdefault(sub_id, {"name": sub_name, "rows": []})
            gsub["rows"].append(r)

        sorted_mains = sorted(grouped.items(), key=lambda kv: kv[1]["name"].lower())

        # Default: expand all on first load so the user sees the structure
        if not self._has_user_toggled and rows:
            for main_id, gmain in sorted_mains:
                self._expanded.add(self._main_key(main_id))
                for sub_id in gmain["subs"].keys():
                    self._expanded.add(self._sub_key(main_id, sub_id))

        tree_rows: list[dict] = []
        for main_id, gmain in sorted_mains:
            subs_map = gmain["subs"]
            main_rows = [r for sub in subs_map.values() for r in sub["rows"]]
            main_count = len(main_rows)
            main_freq = _calc_frequency_text([r["event_date"] for r in main_rows])
            main_key = self._main_key(main_id)
            main_expanded = main_key in self._expanded
            tree_rows.append({
                "nodeType": "main",
                "nodeKey": main_key,
                "level": 0,
                "expanded": main_expanded,
                "hasChildren": True,
                "mainCategory": gmain["name"],
                "subCategory": "",
                "mainCategoryId": main_id,
                "subCategoryId": 0,
                "eventId": -1,
                "eventDate": "",
                "eventTime": "",
                "notes": "",
                "count": main_count,
                "frequency": main_freq,
                "label": gmain["name"],
            })

            if not main_expanded:
                continue

            sorted_subs = sorted(
                subs_map.items(),
                key=lambda kv: (kv[0] != 0 and 0, kv[1]["name"].lower()),  # keep real subs alpha; (no sub) last
            )
            # actually put (no sub-category) last
            sorted_subs = sorted(subs_map.items(), key=lambda kv: (1 if kv[0] == 0 else 0, kv[1]["name"].lower()))

            for sub_id, gsub in sorted_subs:
                sub_rows = gsub["rows"]
                sub_count = len(sub_rows)
                sub_freq = _calc_frequency_text([r["event_date"] for r in sub_rows])
                sub_key = self._sub_key(main_id, sub_id)
                sub_expanded = sub_key in self._expanded
                is_no_sub = (sub_id == 0)
                tree_rows.append({
                    "nodeType": "sub",
                    "nodeKey": sub_key,
                    "level": 1,
                    "expanded": sub_expanded,
                    "hasChildren": True,
                    "mainCategory": gmain["name"],
                    "subCategory": "" if is_no_sub else gsub["name"],
                    "mainCategoryId": main_id,
                    "subCategoryId": sub_id,
                    "eventId": -1,
                    "eventDate": "",
                    "eventTime": "",
                    "notes": "",
                    "count": sub_count,
                    "frequency": sub_freq,
                    "label": gsub["name"],
                })

                if not sub_expanded:
                    continue

                for ev in sub_rows:
                    tree_rows.append({
                        "nodeType": "event",
                        "nodeKey": f"event:{ev['id']}",
                        "level": 2,
                        "expanded": False,
                        "hasChildren": False,
                        "mainCategory": ev["main_name"],
                        "subCategory": ev["sub_name"] or "",
                        "mainCategoryId": int(ev["main_category_id"]),
                        "subCategoryId": int(ev["sub_category_id"]) if ev["sub_category_id"] is not None else 0,
                        "eventId": int(ev["id"]),
                        "eventDate": ev["event_date"],
                        "eventTime": ev["event_time"],
                        "notes": ev["notes"] or "",
                        "count": 0,
                        "frequency": "",
                        "label": "",
                    })

        self._model.set_rows(tree_rows)

    @Slot(str)
    def toggleNode(self, node_key: str) -> None:
        node_key = (node_key or "").strip()
        if not node_key:
            return
        self._has_user_toggled = True
        if node_key in self._expanded:
            self._expanded.remove(node_key)
        else:
            self._expanded.add(node_key)
        self.refreshEvents()

    @Slot()
    def expandAll(self) -> None:
        self._has_user_toggled = True
        rows = self._query_current_event_rows()
        for r in rows:
            main_id = int(r["main_category_id"])
            sub_id = int(r["sub_category_id"]) if r["sub_category_id"] is not None else 0
            self._expanded.add(self._main_key(main_id))
            self._expanded.add(self._sub_key(main_id, sub_id))
        self._rebuild_tree(rows)
        self._update_summary_and_stats(rows)

    @Slot()
    def collapseAll(self) -> None:
        self._has_user_toggled = True
        self._expanded.clear()
        rows = self._query_current_event_rows()
        self._rebuild_tree(rows)
        self._update_summary_and_stats(rows)

    # --- Event CRUD ---
    @Slot(int, int, str, str, str, result=bool)
    def addEvent(self, main_category_id: int, sub_category_id: int, date_str: str, time_str: str, notes: str) -> bool:
        main_category_id = int(main_category_id)
        sub_category_id = int(sub_category_id)
        date_str = (date_str or "").strip()
        time_str = (time_str or "").strip()
        notes = (notes or "").strip()

        ok, err = self._validate_event(main_category_id, sub_category_id, date_str, time_str)
        if not ok:
            self._set_status(err)
            return False

        sub_val = sub_category_id if sub_category_id > 0 else None
        self._conn.execute(
            """
            INSERT INTO events (main_category_id, sub_category_id, event_date, event_time, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (main_category_id, sub_val, date_str, time_str, notes, datetime.now().isoformat(timespec="seconds")),
        )
        self._conn.commit()
        # Auto-expand the target nodes so the new event is visible
        self._expanded.add(self._main_key(main_category_id))
        self._expanded.add(self._sub_key(main_category_id, sub_category_id if sub_category_id > 0 else 0))
        self.refreshEvents()
        when = f"{date_str} {time_str}".strip()
        self._set_status(f"Event added ({when}).")
        return True

    @Slot(int, int, int, str, str, str, result=bool)
    def updateEvent(self, event_id: int, main_category_id: int, sub_category_id: int, date_str: str, time_str: str, notes: str) -> bool:
        event_id = int(event_id)
        main_category_id = int(main_category_id)
        sub_category_id = int(sub_category_id)
        date_str = (date_str or "").strip()
        time_str = (time_str or "").strip()
        notes = (notes or "").strip()

        ok, err = self._validate_event(main_category_id, sub_category_id, date_str, time_str)
        if not ok:
            self._set_status(err)
            return False

        sub_val = sub_category_id if sub_category_id > 0 else None
        self._conn.execute(
            """
            UPDATE events
            SET main_category_id = ?, sub_category_id = ?, event_date = ?, event_time = ?, notes = ?
            WHERE id = ?
            """,
            (main_category_id, sub_val, date_str, time_str, notes, event_id),
        )
        self._conn.commit()
        self._expanded.add(self._main_key(main_category_id))
        self._expanded.add(self._sub_key(main_category_id, sub_category_id if sub_category_id > 0 else 0))
        self.refreshEvents()
        self._set_status("Event updated.")
        return True

    @Slot(int, result=bool)
    def deleteEvent(self, event_id: int) -> bool:
        self._conn.execute("DELETE FROM events WHERE id = ?", (int(event_id),))
        self._conn.commit()
        self.refreshEvents()
        self._set_status("Event deleted.")
        return True

    def _validate_event(self, main_category_id: int, sub_category_id: int, date_str: str, time_str: str) -> tuple[bool, str]:
        if main_category_id <= 0:
            return False, "Main category is required."
        m = self._conn.execute("SELECT id FROM main_categories WHERE id = ?", (main_category_id,)).fetchone()
        if not m:
            return False, "Selected main category no longer exists."
        if sub_category_id > 0:
            s = self._conn.execute(
                "SELECT id FROM sub_categories WHERE id = ? AND main_category_id = ?",
                (sub_category_id, main_category_id),
            ).fetchone()
            if not s:
                return False, "Selected sub-category does not belong to the main category."
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
        except ValueError:
            return False, "Date must be YYYY-MM-DD (e.g. 2026-12-16)."
        if time_str:
            try:
                datetime.strptime(time_str, "%H:%M")
            except ValueError:
                return False, "Time must be HH:MM (e.g. 14:30) or left empty."
        return True, ""

    # --- Category CRUD ---
    @Slot(str, result=int)
    def addMainCategory(self, name: str) -> int:
        name = (name or "").strip()
        if not name:
            self._set_status("Category name cannot be empty.")
            return -1
        existing = self._conn.execute(
            "SELECT id FROM main_categories WHERE name = ? COLLATE NOCASE", (name,)
        ).fetchone()
        if existing:
            self._set_status("A main category with that name already exists.")
            return int(existing["id"])
        cur = self._conn.execute("INSERT INTO main_categories (name) VALUES (?)", (name,))
        self._conn.commit()
        self.refreshMainCategories()
        self.refreshEvents()
        self._set_status(f"Category '{name}' added.")
        return int(cur.lastrowid)

    @Slot(int, str, result=bool)
    def renameMainCategory(self, category_id: int, new_name: str) -> bool:
        category_id = int(category_id)
        new_name = (new_name or "").strip()
        if not new_name:
            self._set_status("Category name cannot be empty.")
            return False
        dup = self._conn.execute(
            "SELECT id FROM main_categories WHERE name = ? COLLATE NOCASE AND id != ?",
            (new_name, category_id),
        ).fetchone()
        if dup:
            self._set_status("Another main category already has that name.")
            return False
        self._conn.execute("UPDATE main_categories SET name = ? WHERE id = ?", (new_name, category_id))
        self._conn.commit()
        self.refreshMainCategories()
        self.refreshEvents()
        self._set_status("Category renamed.")
        return True

    @Slot(int, result=bool)
    def deleteMainCategory(self, category_id: int) -> bool:
        category_id = int(category_id)
        used = self._conn.execute(
            "SELECT COUNT(*) AS c FROM events WHERE main_category_id = ?", (category_id,)
        ).fetchone()["c"]
        if used > 0:
            self._set_status(f"Cannot delete: category is used by {used} event(s).")
            return False
        sub_used = self._conn.execute(
            "SELECT COUNT(*) AS c FROM sub_categories WHERE main_category_id = ?", (category_id,)
        ).fetchone()["c"]
        # subcategories may exist but no events; remove them if not referenced
        if sub_used > 0:
            # check if any of those subs are referenced
            ref = self._conn.execute(
                """
                SELECT COUNT(*) AS c FROM events e
                JOIN sub_categories s ON s.id = e.sub_category_id
                WHERE s.main_category_id = ?
                """,
                (category_id,),
            ).fetchone()["c"]
            if ref > 0:
                self._set_status(f"Cannot delete: sub-categories are used by {ref} event(s).")
                return False
            self._conn.execute("DELETE FROM sub_categories WHERE main_category_id = ?", (category_id,))
        self._conn.execute("DELETE FROM main_categories WHERE id = ?", (category_id,))
        self._conn.commit()
        if self._filter_main_category_id == category_id:
            self._filter_main_category_id = 0
            self.filterMainCategoryIdChanged.emit()
        self.refreshMainCategories()
        self.refreshEvents()
        self._set_status("Category deleted.")
        return True

    @Slot(int, str, result=int)
    def addSubCategory(self, main_category_id: int, name: str) -> int:
        main_category_id = int(main_category_id)
        name = (name or "").strip()
        if main_category_id <= 0:
            self._set_status("Select a main category first.")
            return -1
        if not name:
            self._set_status("Sub-category name cannot be empty.")
            return -1
        existing = self._conn.execute(
            "SELECT id FROM sub_categories WHERE main_category_id = ? AND name = ? COLLATE NOCASE",
            (main_category_id, name),
        ).fetchone()
        if existing:
            self._set_status("That sub-category already exists.")
            return int(existing["id"])
        cur = self._conn.execute(
            "INSERT INTO sub_categories (main_category_id, name) VALUES (?, ?)",
            (main_category_id, name),
        )
        self._conn.commit()
        self.refreshSubCategories(main_category_id)
        self._refresh_filter_subcategories()
        self.refreshEvents()
        self._set_status(f"Sub-category '{name}' added.")
        return int(cur.lastrowid)

    @Slot(int, str, result=bool)
    def renameSubCategory(self, sub_category_id: int, new_name: str) -> bool:
        sub_category_id = int(sub_category_id)
        new_name = (new_name or "").strip()
        if not new_name:
            self._set_status("Sub-category name cannot be empty.")
            return False
        row = self._conn.execute(
            "SELECT main_category_id FROM sub_categories WHERE id = ?", (sub_category_id,)
        ).fetchone()
        if not row:
            self._set_status("Sub-category not found.")
            return False
        main_id = int(row["main_category_id"])
        dup = self._conn.execute(
            """
            SELECT id FROM sub_categories
            WHERE main_category_id = ? AND name = ? COLLATE NOCASE AND id != ?
            """,
            (main_id, new_name, sub_category_id),
        ).fetchone()
        if dup:
            self._set_status("Another sub-category already has that name.")
            return False
        self._conn.execute("UPDATE sub_categories SET name = ? WHERE id = ?", (new_name, sub_category_id))
        self._conn.commit()
        self.refreshSubCategories(main_id)
        self._refresh_filter_subcategories()
        self.refreshEvents()
        self._set_status("Sub-category renamed.")
        return True

    @Slot(int, result=bool)
    def deleteSubCategory(self, sub_category_id: int) -> bool:
        sub_category_id = int(sub_category_id)
        row = self._conn.execute(
            "SELECT main_category_id FROM sub_categories WHERE id = ?", (sub_category_id,)
        ).fetchone()
        if not row:
            self._set_status("Sub-category not found.")
            return False
        main_id = int(row["main_category_id"])
        used = self._conn.execute(
            "SELECT COUNT(*) AS c FROM events WHERE sub_category_id = ?", (sub_category_id,)
        ).fetchone()["c"]
        if used > 0:
            self._set_status(f"Cannot delete: sub-category is used by {used} event(s).")
            return False
        self._conn.execute("DELETE FROM sub_categories WHERE id = ?", (sub_category_id,))
        self._conn.commit()
        if self._filter_sub_category_id == sub_category_id:
            self._filter_sub_category_id = 0
            self.filterSubCategoryIdChanged.emit()
        self.refreshSubCategories(main_id)
        self._refresh_filter_subcategories()
        self.refreshEvents()
        self._set_status("Sub-category deleted.")
        return True

    # --- Helpers for QML ---
    @Slot(result=str)
    def currentDate(self) -> str:
        return datetime.now().strftime("%Y-%m-%d")

    @Slot(result=str)
    def currentTime(self) -> str:
        return datetime.now().strftime("%H:%M")

    @Slot(result=str)
    def dbPath(self) -> str:
        return str(_db_path())

    def close(self) -> None:
        try:
            self._conn.close()
        except Exception:
            pass


def main() -> int:
    # Use Material style
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Material")
    os.environ.setdefault("QT_QUICK_CONTROLS_MATERIAL_THEME", "Light")
    os.environ.setdefault("QT_QUICK_CONTROLS_MATERIAL_ACCENT", "Teal")

    app = QGuiApplication(sys.argv)
    app.setOrganizationName("EventTracker")
    app.setApplicationName("Event Tracker")

    backend = Backend()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("backend", backend)
    # Expose the app dir so QML can resolve icon paths reliably
    app_dir = Path(__file__).resolve().parent
    engine.rootContext().setContextProperty("appDir", str(app_dir))

    qml_file = app_dir / "Main.qml"
    engine.load(QUrl.fromLocalFile(str(qml_file)))

    if not engine.rootObjects():
        backend.close()
        return 1

    exit_code = app.exec()
    backend.close()
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
