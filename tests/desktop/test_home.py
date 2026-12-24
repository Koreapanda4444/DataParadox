from PySide6.QtCore import QSettings
from dataparadox.desktop.i18n import Preferences
from dataparadox.desktop.app import MainWindow


def test_project_home_creates_reopens_sample_and_persists_preferences(qtbot,tmp_path):
    prefs=Preferences(QSettings(str(tmp_path/'ui.ini'),QSettings.Format.IniFormat));w=MainWindow(prefs);qtbot.addWidget(w)
    path=tmp_path/'project.dpx';assert w.create_project(path,'Research')
    identifier=w.project.get('project_id');assert w.pages['home'].recentList.count()==1
    assert w.open_project(path) and w.project.get('project_id')==identifier
    sample=tmp_path/'sample.dpx';assert w.load_sample_project(sample)
    assert not w.project.configuration('metric')[1] and w.pending_source_path.endswith('sample.csv')
    w.pages['settings'].language.setCurrentIndex(1);w.pages['settings'].save_preferences()
    assert prefs.language=='en'
