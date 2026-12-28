import csv,errno,json,sqlite3
from pathlib import Path
from uuid import uuid4
from openpyxl import Workbook
import pytest
from dataparadox.configuration import load_config
from dataparadox.desktop.projects import ProjectStore
from dataparadox.desktop.inputs import inspect_input
from dataparadox.desktop.workbooks import inspect_workbook
from dataparadox.desktop.workbook_preview import preview_workbook
from dataparadox.desktop.protocol import JobRequest
from dataparadox.desktop.services import DesktopService,validate_result_artifact
from dataparadox.desktop.preparation import PreparationError

ROOT=Path(__file__).parents[2]


def workbook(tmp_path,rows=None):
    path=tmp_path/"source.xlsx";book=Workbook();sheet=book.active
    if rows is None:
        with (ROOT/"examples/simpson.csv").open() as stream:
            rows=[row if index==0 else [int(value) if value.isdigit() else value for value in row] for index,row in enumerate(csv.reader(stream))]
    for row in rows:sheet.append(row)
    book.save(path);book.close();return path


def project(tmp_path):
    store=ProjectStore.create(tmp_path/"work.dpx","Snapshot")
    source=inspect_input(ROOT/"examples/simpson.csv")
    store.attach_source(source["source_path"],source["input_fingerprint"],source["schema_fingerprint"],source["parse_options"])
    return store


def request(store,path,**options):
    selection={"source_path":str(path),"input_fingerprint":inspect_workbook(path)["input_fingerprint"],"sheet":"Sheet",**options}
    preview=preview_workbook(selection)
    return JobRequest(action="excel_commit",project_path=str(store.path),project_id=store.get("project_id"),
        payload=selection|{"approved":True,"preview_fingerprint":preview["preview_fingerprint"],"expected_active_version":store.get("active_input_version_id")})


def test_snapshot_uses_core_parquet_and_resets_approvals_without_changing_history(tmp_path):
    path=workbook(tmp_path);original=path.read_bytes()
    with project(tmp_path) as store:
        metric=load_config(ROOT/"examples/metric.yaml")|{"independence_confirmed":True};store.save_configuration("metric",metric,confirmed=True)
        old=DesktopService().analyze({"source":{key:store.source()[key] for key in ("source_path","input_fingerprint","parse_options")},"mode":"audit","metric":load_config(ROOT/"examples/metric.yaml"),"claim":load_config(ROOT/"examples/claim_m010.yaml")})
        run=store.begin_run("audit",store.source()["input_fingerprint"]);store.finish_run(run,"completed",old,validate=validate_result_artifact)
        before=store.internal_path(store.run(run)["artifact_path"]).read_bytes()
        job=request(store,path);result=DesktopService().execute(job)
        assert result.payload["input_committed"] and result.payload["input_version_id"]==job.job_id
        assert store.get("active_input_version_id")==job.job_id
        assert store.source()["input_fingerprint"]!=old["run"]["input_fingerprint"]
        assert store.connection.execute("SELECT count(*) FROM input_versions").fetchone()[0]==2
        assert store.internal_path(store.run(run)["artifact_path"]).read_bytes()==before
        assert store.configuration("metric")[1] is False
        assert store.configuration("metric")[0]["independence_confirmed"] is False
        reference={key:store.source()[key] for key in ("source_path","input_fingerprint","parse_options")}
        for threshold,count in (("0",2),("0.05",0),("0.10",0)):
            claim=load_config(ROOT/"examples/claim_m010.yaml")|{"minimum_effect":threshold}
            artifact=DesktopService().analyze({"source":reference,"mode":"audit","metric":load_config(ROOT/"examples/metric.yaml"),"claim":claim})
            assert artifact["baseline_metrics"]["effect_exact"]=={"numerator":43,"denominator":240}
            assert artifact["manifest"]["witness_item_count"]==count
    assert path.read_bytes()==original


def test_formula_outside_preview_cannot_activate_a_snapshot(tmp_path):
    path=workbook(tmp_path,[["value"],[1],["=1+1"]])
    with project(tmp_path) as store:
        active=store.get("active_input_version_id");job=request(store,path,preview_rows=1)
        with pytest.raises(PreparationError,match="formulas"):DesktopService().execute(job)
        assert store.get("active_input_version_id")==active
        assert not list((store.data_dir/"staging").glob("*"))


def test_cancel_and_disk_full_keep_previous_input_and_clean_private_stage(tmp_path,monkeypatch):
    path=workbook(tmp_path)
    with project(tmp_path) as store:
        active=store.get("active_input_version_id");job=request(store,path);cancel=[False]
        def progress(phase,**counts):
            if phase=="preparing" and counts.get("processed_count",0)>0:cancel[0]=True
        with pytest.raises(PreparationError,match="cancelled"):DesktopService().execute(job,cancelled=lambda:cancel[0],progress=progress)
        assert store.get("active_input_version_id")==active
        import polars as pl
        def disk_full(*a,**kw):raise OSError(errno.ENOSPC,"synthetic disk full")
        monkeypatch.setattr(pl.DataFrame,"write_parquet",disk_full)
        with pytest.raises(OSError):DesktopService().execute(request(store,path))
        assert store.get("active_input_version_id")==active
        assert not list((store.data_dir/"staging").glob("*"))


def test_metadata_failure_and_collision_do_not_overwrite_or_activate(tmp_path,monkeypatch):
    path=workbook(tmp_path)
    with project(tmp_path) as store:
        active=store.get("active_input_version_id");job=request(store,path)
        def fail(*a,**kw):raise sqlite3.OperationalError("synthetic transaction failure")
        with monkeypatch.context() as patch:
            patch.setattr(ProjectStore,"commit_prepared_input",fail)
            with pytest.raises(sqlite3.OperationalError):DesktopService().execute(job)
        assert store.get("active_input_version_id")==active
        assert not (store.data_dir/"inputs"/job.job_id).exists()
        job=request(store,path);target=store.internal_path("inputs/"+job.job_id);target.mkdir()
        marker=target/"user.txt";marker.write_text("preserve")
        with pytest.raises(FileExistsError):DesktopService().execute(job)
        assert marker.read_text()=="preserve" and store.get("active_input_version_id")==active


def test_trailing_blank_header_is_not_silently_dropped(tmp_path):
    path=workbook(tmp_path,[["one",None],[1,2]])
    preview=preview_workbook({"source_path":str(path),"input_fingerprint":inspect_workbook(path)["input_fingerprint"],"sheet":"Sheet"})
    assert preview["total_columns"]==2 and preview["mapping_required"]


def test_snapshot_commit_uses_actual_worker_and_returns_the_committed_version(qtbot,tmp_path):
    from dataparadox.desktop.jobs import JobManager
    path=workbook(tmp_path)
    with project(tmp_path) as store:
        job=request(store,path);manager=JobManager();received=[]
        manager.completed.connect(lambda request,result:received.append(result))
        identifier=manager.start("excel_commit",job.payload,project_path=str(store.path))
        qtbot.waitUntil(lambda:not manager.busy,timeout=30000)
        assert len(received)==1 and received[0].payload["input_committed"]
        assert received[0].payload["input_version_id"]==identifier
        assert store.get("active_input_version_id")==identifier


def test_cancel_after_atomic_commit_returns_saved_input_instead_of_discarding_it(tmp_path,monkeypatch,capsys):
    from dataparadox.desktop import worker
    path=workbook(tmp_path)
    with project(tmp_path) as store:
        job=request(store,path);folder=tmp_path/"ipc";folder.mkdir();request_file=folder/"request.json";request_file.write_text(job.model_dump_json())
        original=ProjectStore.commit_prepared_input
        def commit_then_cancel(self,*args,**kwargs):
            result=original(self,*args,**kwargs);(folder/"cancel.flag").write_text("cancel");return result
        monkeypatch.setattr(ProjectStore,"commit_prepared_input",commit_then_cancel)
        assert worker.main([str(request_file)])==0
        from dataparadox.desktop.protocol import JobResult
        result=JobResult.model_validate_json((folder/"result.json").read_text())
        assert result.payload["input_committed"] and store.get("active_input_version_id")==job.job_id
        assert json.loads(capsys.readouterr().out.splitlines()[-1])["event"]=="result"


def test_gui_explicit_consent_commit_and_reopen_without_duplicate_versions(qtbot,tmp_path,monkeypatch):
    from PySide6.QtCore import QSettings
    from PySide6.QtWidgets import QMessageBox
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    path=workbook(tmp_path)
    w=MainWindow(Preferences(QSettings(str(tmp_path/'ui.ini'),QSettings.Format.IniFormat)));qtbot.addWidget(w);w.show()
    assert w.create_project(tmp_path/'gui.dpx','Workbook')
    w.request_import(path);qtbot.waitUntil(lambda:not w.jobs.busy,timeout=20000)
    panel=w.pages['data'].excelPanel;panel.request_preview();qtbot.waitUntil(lambda:not w.jobs.busy,timeout=20000)
    monkeypatch.setattr(QMessageBox,'question',lambda *a,**kw:QMessageBox.StandardButton.No)
    panel.request_commit();assert w.project.source() is None
    monkeypatch.setattr(QMessageBox,'question',lambda *a,**kw:QMessageBox.StandardButton.Yes)
    panel.request_commit();qtbot.waitUntil(lambda:not w.jobs.busy,timeout=30000)
    identifier=w.project.get('active_input_version_id');assert identifier and w.dataset['input_version_id']==identifier
    assert w.pages['data'].lastPage['total_rows']==4
    source=w.project.source();w.request_import(source['source_path'],source['parse_options'],expected_fingerprint=source['input_fingerprint'],input_version_id=identifier)
    qtbot.waitUntil(lambda:not w.jobs.busy,timeout=30000)
    assert w.project.connection.execute('SELECT count(*) FROM input_versions').fetchone()[0]==1
    assert w.dataset['input_version_id']==identifier


def test_recovery_preserves_committed_altered_unknown_and_live_files(tmp_path,monkeypatch):
    import os
    from dataparadox.desktop import prepared_inputs as module
    with project(tmp_path) as store:
        monkeypatch.setattr(module,'_process_alive',lambda pid:pid==os.getpid())
        def orphan(kind,pid=-1,altered=False,unknown=False):
            identifier=str(uuid4());folder=store.internal_path(kind+'/'+identifier);folder.mkdir(parents=True)
            receipt={'format':1,'project_id':store.get('project_id'),'operation_id':identifier,'pid':pid}
            if kind=='inputs':
                data=folder/'data.parquet';data.write_bytes(b'snapshot');receipt.update(snapshot_relative='inputs/'+identifier+'/data.parquet',input_fingerprint=module.file_fingerprint(data))
                if altered:data.write_bytes(b'user altered')
            if unknown:(folder/'user.txt').write_text('preserve')
            (folder/'owner.json').write_text(json.dumps(receipt));return folder
        dead=orphan('inputs');altered=orphan('inputs',altered=True);unknown=orphan('staging',unknown=True);live=orphan('staging',os.getpid())
        result=DesktopService().execute(request(store,workbook(tmp_path)))
        committed=Path(result.payload['source_path'])
        assert module.recover_preparations(store)==1 and not dead.exists()
        assert altered.exists() and unknown.exists() and live.exists() and committed.exists()
