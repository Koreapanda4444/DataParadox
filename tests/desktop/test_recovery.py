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
