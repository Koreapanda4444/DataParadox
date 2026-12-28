from dataparadox.desktop.theme import PALETTES, apply_theme


def test_palette_roles_and_live_theme_keep_focused_editor(qapp):
    from PySide6.QtWidgets import QLineEdit
    editor = QLineEdit("unfinished draft"); editor.show(); editor.setFocus()
    for mode in ("light", "dark", "system"):
        apply_theme(qapp, mode)
        assert editor.text() == "unfinished draft"
        assert "QTableView:focus" in qapp.styleSheet()
    assert set(PALETTES["light"]) == set(PALETTES["dark"])
