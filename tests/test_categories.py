"""Tests for CategoryTreeModel and the tree-based category management dialog."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtQml import QQmlApplicationEngine

from tests.helpers import APP, ROOT, model_rows, wait_until  # noqa: F401 - initializes offscreen QGuiApplication
from backend import Backend
from theme import Theme


class CategoryTreeTests(unittest.TestCase):
    def test_category_tree_model_hierarchy_counts_and_toggle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            backend = Backend(db_path=Path(tmp) / "cats.db")
            m1 = backend.addMainCategory("Concerts")
            self.assertGreater(m1, 0)
            self.assertEqual(backend.addMainCategory("Concerts"), -1)

            s1 = backend.addSubCategory(m1, "Indie")
            s2 = backend.addSubCategory(m1, "Jazz")
            self.assertEqual(backend.addSubCategory(m1, "Jazz"), -1)

            m2 = backend.addMainCategory("Health")
            backend.addEvent(m1, s1, "2026-12-10", "20:00", "Show")
            backend.addEvent(m1, 0, "2026-12-11", "", "Acoustic")

            rows = model_rows(backend.categoriesModel)
            self.assertEqual(
                [(r["nodeType"], r["name"], r["level"], r["eventCount"], r["subCount"]) for r in rows],
                [
                    ("main", "Concerts", 0, 2, 2),
                    ("sub", "Indie", 1, 1, 0),
                    ("sub", "Jazz", 1, 0, 0),
                    ("main", "Health", 0, 0, 0),
                ],
            )

            backend.toggleCategoryNode(f"main:{m1}")
            collapsed = model_rows(backend.categoriesModel)
            self.assertEqual([r["name"] for r in collapsed], ["Concerts", "Health"])
            self.assertFalse(collapsed[0]["expanded"])

            s3 = backend.addSubCategory(m1, "Rock")
            self.assertGreater(s3, 0)
            reexpanded = model_rows(backend.categoriesModel)
            self.assertEqual(
                [r["name"] for r in reexpanded],
                ["Concerts", "Indie", "Jazz", "Rock", "Health"],
            )

            self.assertTrue(backend.renameSubCategory(s2, "Bebop"))
            self.assertFalse(backend.deleteSubCategory(s1))
            self.assertTrue(backend.deleteSubCategory(s2))
            self.assertTrue(backend.deleteMainCategory(m2))
            self.assertFalse(backend.deleteMainCategory(m1))

            final_rows = model_rows(backend.categoriesModel)
            self.assertEqual([r["name"] for r in final_rows], ["Concerts", "Indie", "Rock"])
            backend.close()

    def test_categories_dialog_opens_and_renders_tree_without_warnings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            backend = Backend(db_path=tmp_path / "dialog_test.db")
            m1 = backend.addMainCategory("Concerts")
            s1 = backend.addSubCategory(m1, "Indie")
            backend.addEvent(m1, s1, "2026-12-10", "20:00", "Great night")
            backend.addMainCategory("Trips")

            theme = Theme(current_directory=tmp_path / "no_omarchy")
            engine = QQmlApplicationEngine()
            warnings: list[str] = []
            engine.warnings.connect(lambda errs: warnings.extend(e.toString() for e in errs))
            engine.rootContext().setContextProperty("backend", backend)
            engine.rootContext().setContextProperty("theme", theme)
            engine.rootContext().setContextProperty("appDir", str(ROOT))
            engine.load(QUrl.fromLocalFile(str(ROOT / "Main.qml")))

            win = engine.rootObjects()[0]
            self.assertEqual(warnings, [], f"Unexpected QML warnings: {warnings}")

            cat_dialog = next(
                (c for c in win.findChildren(object) if c.property("title") == "Manage categories"),
                None,
            )
            self.assertIsNotNone(cat_dialog)
            cat_dialog.refreshLists()
            cat_dialog.open()
            self.assertTrue(wait_until(lambda: bool(cat_dialog.property("opened"))))
            self.assertEqual(backend.categoriesModel.count, 3)

            cat_dialog.startEdit(f"main:{m1}", "Concerts")
            self.assertEqual(cat_dialog.property("editingNodeKey"), f"main:{m1}")
            cat_dialog.commitEdit("main", m1, 0, "Live Music")
            self.assertEqual(cat_dialog.property("editingNodeKey"), "")
            self.assertEqual(
                [r["name"] for r in model_rows(backend.categoriesModel)],
                ["Live Music", "Indie", "Trips"],
            )
            self.assertEqual(warnings, [], f"Unexpected QML warnings after opening dialog: {warnings}")

            cat_dialog.close()
            win.close()
            del cat_dialog, win, engine
            APP.processEvents()
            backend.close()


if __name__ == "__main__":
    unittest.main()
