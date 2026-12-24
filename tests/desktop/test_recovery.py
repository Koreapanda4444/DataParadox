import json
from pathlib import Path
from dataparadox.desktop.protocol import JobRequest
from dataparadox.desktop import worker


def test_disk_full_is_sanitized_and_no_finished_result_is_published(monkeypatch,tmp_path,capsys):
    request=JobRequest(action='verify_source',payload={'source_path':'/private/person.csv','input_fingerprint':'sha256:'+'0'*64})
    path=tmp_path/'request.json';path.write_text(request.model_dump_json())
    def disk_full(*args,**kwargs):raise OSError(28,'disk full at /private/person.csv')
    monkeypatch.setattr(worker,'atomic_write',disk_full)
    assert worker.main([str(path)])==1
    events=[json.loads(line) for line in capsys.readouterr().out.splitlines()]
    assert events[-1]['error_code']=='disk_full' and all('/private/person' not in json.dumps(e) for e in events)
    assert not (tmp_path/'result.json').exists()


def test_delivery_or_cancel_after_worker_commit_never_erases_valid_canonical_run(qtbot,tmp_path):
    from pathlib import Path
    from PySide6.QtCore import QSettings
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    from dataparadox.desktop.protocol import JobRequest
    from dataparadox.desktop.services import validate_result_artifact
    from dataparadox.engine import audit
    from dataparadox.configuration import load_config
    root=Path(__file__).parents[2]
    w=MainWindow(Preferences(QSettings(str(tmp_path/'ui.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(w);assert w.create_project(tmp_path/'recovery.dpx','Recovery')
    artifact=audit(root/'examples/simpson.csv',load_config(root/'examples/metric.yaml'),load_config(root/'examples/claim.yaml'))
    identifier=w.project.begin_run('audit');w.project.finish_run(identifier,'completed',artifact,validate=validate_result_artifact);fingerprint=w.project.run(identifier)['artifact_fingerprint']
    request=JobRequest(action='analyze',run_id=identifier,project_path=str(w.project.path))
    w.consume_job_failure(request,'cancelled')
    assert w.project.run(identifier)['status']=='completed' and w.project.run(identifier)['artifact_fingerprint']==fingerprint
    assert w.project.read_artifact(identifier)==artifact and w.last_error=='canonical_saved_delivery_interrupted'
    other=w.project.begin_run('audit');w.consume_job_failure(request.model_copy(update={'run_id':other}),'cancelled')
    assert w.project.run(other)['status']=='cancelled' and not w.project.run(other)['artifact_path']
