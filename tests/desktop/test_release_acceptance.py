from PySide6.QtCore import QSettings
from dataparadox.desktop.json_tree import JsonTree
from dataparadox.desktop.app import MainWindow,PAGES
from dataparadox.desktop.i18n import Preferences,STRINGS


def test_large_structured_result_tail_is_accessible_without_eager_tree_copy(qtbot):
    tree=JsonTree();qtbot.addWidget(tree);tree.set_value({'scenarios':[{'id':i} for i in range(1001)]})
    root=tree.topLevelItem(0);assert root.childCount()==1
    root.setExpanded(True);assert root.childCount()==201
    page=root.child(200);page.setExpanded(True)
    assert page.child(0).text(0)=='200'
    while page.childCount()==201:page=page.child(200);page.setExpanded(True)
    last=page.child(page.childCount()-1);last.setExpanded(True)
    assert last.child(0).text(1)=='1000'


def test_languages_themes_and_keyboard_access_remain_available(qtbot,tmp_path):
    w=MainWindow(Preferences(QSettings(str(tmp_path/'prefs.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(w);w.show()
    for language in ('ko','en'):
        for theme in ('light','dark'):
            w.prefs.update(language=language,theme=theme,scale=1.5)
            for key,_ in PAGES:w.navigate(key);assert w.pages[key].title.text()==w.prefs.text('nav.'+key)
            assert w.newAction.text()==w.prefs.text('new_project')
    for key in ('input_timezone','event_a_definition','missing_time_policy','phase.evaluating','defer_missing','exclude_accounted'):
        assert key in STRINGS and all(STRINGS[key])
    assert 'DataParadox Desktop user guide' in w.pages['settings'].guide.toPlainText()


def test_large_text_page_can_scroll_to_task_controls(qtbot,tmp_path):
    from PySide6.QtWidgets import QScrollArea
    w=MainWindow(Preferences(QSettings(str(tmp_path/'large.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(w);w.prefs.update(scale=1.5);w.resize(960,640);w.show();w.navigate('run')
    container=w.stack.currentWidget();assert isinstance(container,QScrollArea)
    button=w.pages['run'].startButton;container.ensureWidgetVisible(button);qtbot.wait(20)
    position=button.mapTo(container.viewport(),button.rect().center())
    assert container.viewport().rect().contains(position)
