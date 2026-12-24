import pytest
from PySide6.QtCore import QSettings
from dataparadox.desktop.app import MainWindow
from dataparadox.desktop.i18n import Preferences


def test_guided_metric_requires_confirmation_and_preserves_kind_contract(qtbot,tmp_path):
    prefs=Preferences(QSettings(str(tmp_path/'ui.ini'),QSettings.Format.IniFormat));w=MainWindow(prefs);qtbot.addWidget(w)
    from dataparadox.desktop.inputs import inspect_input
    from dataparadox.desktop.preview import query_page
    w.request_import=lambda path,options=None,**kw:w.accept_input(inspect_input(path,options))
    w.request_preview=lambda request:w.pages['data'].apply_page(query_page(request))
    assert w.load_sample_project(tmp_path/'sample.dpx')
    editor=w.pages['setup'].metricEditor
    with pytest.raises(ValueError,match='confirm'):editor.metric_spec()
    editor.confirm.setChecked(True);m=editor.metric_spec()
    assert m.numerator=='admitted_count' and m.denominator=='applicants_count' and not m.independence_confirmed
    editor.validate_and_save();assert w.project.configuration('metric')[1]
    editor.kind.setCurrentIndex(editor.kind.findData('arithmetic_mean'))
    assert not editor.confirm.isChecked()
    editor.fields['value_sum'].setCurrentIndex(editor.fields['value_sum'].findData('admitted_count'))
    editor.fields['observation_count'].setCurrentIndex(editor.fields['observation_count'].findData('applicants_count'))
    editor.confirm.setChecked(True);mean=editor.metric_spec()
    assert mean.kind=='arithmetic_mean' and mean.numerator is None
