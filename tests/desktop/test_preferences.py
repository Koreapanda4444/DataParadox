from PySide6.QtCore import QSettings
from dataparadox.desktop.i18n import Preferences,STATES
from dataparadox.desktop.app import MainWindow


def test_language_theme_and_statistical_state_distinctions(qtbot,tmp_path):
    prefs=Preferences(QSettings(str(tmp_path/'settings.ini'),QSettings.Format.IniFormat))
    w=MainWindow(prefs);qtbot.addWidget(w);w.show()
    prefs.update(language='en',theme='dark',scale=1.25)
    assert w.navigation.item(0).text()=='Projects'
    assert prefs.state('no_flip_within_declared_space')!=prefs.state('no_flip_in_evaluated_candidates')
    assert prefs.state('strict_simpson_reversal')!=prefs.state('observed_with_full_coverage')
    prefs.update(language='ko',theme='light')
    assert w.navigation.item(0).text()=='프로젝트'
    assert '미실시' in prefs.state('not_validated')
    assert all(pair[0] and pair[1] for pair in STATES.values())
    assert Preferences(prefs.settings).language=='ko'
