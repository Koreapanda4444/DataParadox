from dataparadox.desktop.theme import PALETTES, apply_theme


def test_palette_roles_and_live_theme_keep_focused_editor(qapp):
    from PySide6.QtWidgets import QLineEdit
    editor = QLineEdit("unfinished draft"); editor.show(); editor.setFocus()
    for mode in ("light", "dark", "system"):
        apply_theme(qapp, mode)
        assert editor.text() == "unfinished draft"
        assert "QTableView:focus" in qapp.styleSheet()
    assert set(PALETTES["light"]) == set(PALETTES["dark"])


def test_small_viewport_keeps_all_navigation_targets(qtbot, tmp_path):
    from PySide6.QtCore import QSettings, Qt
    from dataparadox.desktop.app import MainWindow, PAGES
    from dataparadox.desktop.i18n import Preferences
    w = MainWindow(Preferences(QSettings(str(tmp_path / "ui.ini"), QSettings.Format.IniFormat)))
    qtbot.addWidget(w); w.show(); w.resize(1024, 720); qtbot.wait(20)
    assert w.navigation.width() == 64
    for key, _ in PAGES:
        w.navigate(key)
        assert w.pages[key].isVisible()
        assert w.stack.currentWidget().horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAlwaysOff
    w.toggle_navigation(); w.resize(1280, 900); qtbot.wait(20)
    w.toggle_navigation()
    assert w.navigation.width() == 200


def test_table_sort_keeps_stable_identity_and_full_accessible_name(qtbot):
    from PySide6.QtCore import Qt, QPersistentModelIndex
    from dataparadox.desktop.models import ReadOnlyTableModel
    model = ReadOnlyTableModel(["Description", "Value"], [("long name " * 30, 20), ("other", 2)])
    held = QPersistentModelIndex(model.index(0, 0))
    model.sort(1)
    assert model.data(model.index(0, 1)) == "2"
    assert held.row() == 1 and model.data(held, Qt.ItemDataRole.UserRole) == 0
    assert model.data(held, Qt.ItemDataRole.AccessibleTextRole) == "long name " * 30
    assert model.data(model.index(0, 1), Qt.ItemDataRole.TextAlignmentRole) & Qt.AlignmentFlag.AlignRight


def test_primary_overview_has_no_canonical_field_keys(qtbot, tmp_path):
    import json
    from pathlib import Path
    from PySide6.QtCore import QSettings
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    w = MainWindow(Preferences(QSettings(str(tmp_path / "i18n.ini"), QSettings.Format.IniFormat)))
    qtbot.addWidget(w)
    w.display_artifact(json.loads((Path(__file__).parents[1] / "fixtures/desktop-v1/audit.json").read_text()))
    model = w.pages["overview"].countModel
    assert model.columnCount() == 2
    for row in model.rows:
        assert not any("_count" in str(v) for v in row)
    assert w.prefs.state("budget_not_evaluated") == "예산 내 미평가"


def test_live_preferences_keep_draft_cursor_and_job_identity(qtbot, tmp_path):
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QLineEdit
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    w = MainWindow(Preferences(QSettings(str(tmp_path / "retain.ini"), QSettings.Format.IniFormat)))
    qtbot.addWidget(w); w.show(); w.navigate("setup")
    editor = w.pages["setup"].findChildren(QLineEdit)[0]
    editor.setText("Unfinished 값 0.0500"); editor.setFocus(); editor.setSelection(2, 4)
    started = []; w.jobs.busyChanged.connect(lambda x: started.append(x))
    for language, theme in (("en", "dark"), ("ko", "light")):
        w.prefs.update(language=language, theme=theme); qtbot.wait(20)
        assert editor.text() == "Unfinished 값 0.0500"
        assert editor.selectedText() == "fini"
    assert started == []


def test_keyboard_shortcuts_and_empty_state_recovery(qtbot, tmp_path):
    from PySide6.QtCore import QSettings, Qt
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    w = MainWindow(Preferences(QSettings(str(tmp_path / "keys.ini"), QSettings.Format.IniFormat)))
    qtbot.addWidget(w); w.show(); qtbot.wait(20)
    qtbot.keyClick(w, Qt.Key.Key_5, Qt.KeyboardModifier.AltModifier)
    assert w.stack.currentIndex() == 4
    state = w.pages["overview"].emptyState
    assert state.isVisible() and state.accessibleName()
    qtbot.mouseClick(state.button, Qt.MouseButton.LeftButton)
    assert w.stack.currentIndex() == 2
    assert all(not w.windowIcon().pixmap(size, size).isNull() for size in (16,20,24,32,48,256))


def test_overview_answers_question_before_technical_details(qtbot, tmp_path):
    import json
    from pathlib import Path
    from PySide6.QtCore import QSettings
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    w = MainWindow(Preferences(QSettings(str(tmp_path / "hero.ini"), QSettings.Format.IniFormat)))
    qtbot.addWidget(w)
    w.display_artifact(json.loads((Path(__file__).parents[1] / "fixtures/desktop-v1/audit.json").read_text()))
    w.resize(1024, 720); w.navigate("overview"); w.show(); qtbot.wait(20)
    page = w.pages["overview"]
    assert page.effect.text() == "+17.92 %p"
    assert "71.25" in page.observed.text() and "53.33" in page.observed.text()
    assert page.effect.isVisible() and not page.counts.isVisible()
    assert page.effect.mapTo(w, page.effect.rect().bottomRight()).y() < w.height()
