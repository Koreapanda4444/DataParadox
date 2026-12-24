import json,sqlite3
import pytest
from dataparadox.desktop.projects import ProjectStore,ProjectError
from dataparadox.desktop.settings import DiagnosticLog


def test_project_metadata_roundtrip_migration_backup_and_single_run(tmp_path):
    path=tmp_path/'한글 project.dpx'
    with ProjectStore.create(path,'한글 프로젝트') as p:
        identifier=p.get('project_id');p.save_configuration('claim',{'minimum_effect':'0.1'},confirmed=True)
        run=p.begin_run('audit')
        with pytest.raises(ProjectError):p.begin_run('audit')
        assert p.recover_interrupted()==1
        assert p.run(run)['status']=='interrupted'
    assert list(tmp_path.glob('*.backup'))
    with ProjectStore(path) as p:
        assert p.get('project_id')==identifier and p.configuration('claim')==({'minimum_effect':'0.1'},True)
        assert not p.connection.execute("SELECT 1 FROM sqlite_master WHERE name='raw_rows'").fetchone()
    with sqlite3.connect(path) as c:c.execute('PRAGMA user_version=99')
    with pytest.raises(ProjectError,match='newer'):ProjectStore(path)


def test_private_log_whitelist_excludes_source_rows_labels_hashes_and_paths(tmp_path):
    log=DiagnosticLog();log.record('job_failed',source_path='/private/person',raw_row='secret',input_fingerprint='sha256:secret',exit_code=2)
    p=tmp_path/'log.json';log.export(p);text=p.read_text()
    assert all(s not in text for s in ['secret','/private/person','source_path','raw_row','input_fingerprint'])
    assert json.loads(text)['events'][0]['exit_code']==2
