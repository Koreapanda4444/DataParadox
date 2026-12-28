import pytest
from pydantic import ValidationError
from dataparadox.desktop.protocol import JobRequest,JobEvent,JobResult

FP="sha256:"+"0"*64


def test_v2_preparation_requires_typed_ranges_approval_and_rejects_v1():
    assert JobRequest(action="excel_inspect",payload={"source_path":"data.xlsx"}).desktop_protocol_version==2
    selection={"source_path":"data.xlsx","input_fingerprint":FP,"sheet":"표"}
    assert JobRequest(action="excel_preview",payload=selection).payload["header_row"]==1
    for values in ({"first_column":5,"last_column":1},{"last_column":257},{"header_row":0},{"arbitrary_code":"pass"}):
        with pytest.raises(ValidationError):JobRequest(action="excel_preview",payload=selection|values)
    with pytest.raises(ValidationError):JobRequest(action="excel_commit",payload=selection,project_path="a.dpx")
    with pytest.raises(ValidationError):JobRequest(action="excel_commit",payload=selection|{"approved":True})
    with pytest.raises(ValidationError):JobEvent(desktop_protocol_version=1,job_id="old",sequence=1,event="started")


def test_worker_rejects_mismatched_protocol_and_ignores_late_job_events(qtbot):
    from dataparadox.desktop.jobs import JobManager
    class Process:
        killed=False
        def readAllStandardOutput(self):return self.output
        def kill(self):self.killed=True
    manager=JobManager();request=JobRequest(action="excel_inspect",payload={"source_path":"data.xlsx"})
    manager.request=request;manager._active=True;manager.process=Process()
    manager.process.output=JobEvent(job_id=request.job_id,sequence=1,event="started").model_dump_json().replace('"desktop_protocol_version":2','"desktop_protocol_version":1').encode()+b"\n"
    manager._read("different-job")
    assert manager.sequence==0 and not manager.process.killed
    manager._read(request.job_id)
    assert manager.process.killed and manager.abort_reason=="protocol_version_mismatch"


def test_worker_version_error_is_explicit_and_does_not_dump_private_request(tmp_path):
    import subprocess,sys,json
    request=JobRequest(action="excel_inspect",payload={"source_path":"/private/person/secret.xlsx"}).model_dump()
    request["desktop_protocol_version"]=1
    path=tmp_path/"request.json";path.write_text(json.dumps(request))
    result=subprocess.run([sys.executable,"-m","dataparadox.desktop.launcher","--worker",str(path)],capture_output=True,text=True,timeout=20)
    assert result.returncode==1 and result.stderr==""
    event=JobEvent.model_validate_json(result.stdout)
    assert event.error_code=="protocol_version_mismatch"
    assert "secret" not in result.stdout
