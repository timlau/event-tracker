"""Qt list models backing the event tree and category management tree."""

from __future__ import annotations

from PySide6.QtCore import (
    QAbstractListModel,
    QByteArray,
    QModelIndex,
    QObject,
    QPersistentModelIndex,
    Property,
    Qt,
    Signal,
)


class DictListModel(QAbstractListModel):
    """QAbstractListModel backed by a list of dictionaries keyed by role name."""

    ROLES: dict[int, str] = {}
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
        key = self.ROLES.get(role)
        if key is None:
            return None
        return self._rows[index.row()].get(key)

    def roleNames(self) -> dict[int, QByteArray]:
        return {role: QByteArray(name.encode("utf-8")) for role, name in self.ROLES.items()}

    def set_rows(self, rows: list[dict]) -> None:
        self.beginResetModel()
        self._rows = rows
        self.endResetModel()
        self.countChanged.emit()

    @Property(int, notify=countChanged)
    def count(self) -> int:
        return len(self._rows)


class EventTreeModel(DictListModel):
    """Flattened tree model for main categories, sub-categories, and events."""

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

    ROLES = {
        NodeTypeRole: "nodeType",
        NodeKeyRole: "nodeKey",
        LevelRole: "level",
        ExpandedRole: "expanded",
        HasChildrenRole: "hasChildren",
        MainCategoryRole: "mainCategory",
        SubCategoryRole: "subCategory",
        MainCategoryIdRole: "mainCategoryId",
        SubCategoryIdRole: "subCategoryId",
        EventIdRole: "eventId",
        EventDateRole: "eventDate",
        EventTimeRole: "eventTime",
        NotesRole: "notes",
        CountRole: "count",
        FrequencyRole: "frequency",
        LabelRole: "label",
    }


class CategoryTreeModel(DictListModel):
    """Flattened tree model for managing main categories and sub-categories."""

    NodeTypeRole = Qt.UserRole + 1
    NodeKeyRole = Qt.UserRole + 2
    LevelRole = Qt.UserRole + 3
    ExpandedRole = Qt.UserRole + 4
    HasChildrenRole = Qt.UserRole + 5
    MainCategoryIdRole = Qt.UserRole + 6
    SubCategoryIdRole = Qt.UserRole + 7
    NameRole = Qt.UserRole + 8
    ParentNameRole = Qt.UserRole + 9
    EventCountRole = Qt.UserRole + 10
    SubCountRole = Qt.UserRole + 11

    ROLES = {
        NodeTypeRole: "nodeType",
        NodeKeyRole: "nodeKey",
        LevelRole: "level",
        ExpandedRole: "expanded",
        HasChildrenRole: "hasChildren",
        MainCategoryIdRole: "mainCategoryId",
        SubCategoryIdRole: "subCategoryId",
        NameRole: "name",
        ParentNameRole: "parentName",
        EventCountRole: "eventCount",
        SubCountRole: "subCount",
    }
