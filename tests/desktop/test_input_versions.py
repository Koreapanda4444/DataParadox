import json, shutil, sqlite3
from pathlib import Path
import pytest
from dataparadox.desktop.projects import ProjectStore
from dataparadox.desktop.services import validate_result_artifact
from dataparadox.desktop.inputs import inspect_input

FIXTURE=Path(__file__).parents[1]/"fixtures/desktop-v1"


def copy_v1(tmp_path):
    path=tmp_path/"old.dpx";shutil.copyfile(FIXTURE/"baseline.dpx",path)
    shutil.copytree(FIXTURE/"baseline.dpx.data",Path(str(path)+".data"))
    return path


def test_v1_migration_keeps_runs_unknown_and_canonical_immutable(tmp_path):
    path=copy_v1(tmp_path)
    before={str(p.relative_to(Path(str(path)+".data"))):p.read_bytes() for p in Path(str(path)+".data").rglob("*") if p.is_file()}
    with ProjectStore(path) as store:
        assert store.connection.execute("PRAGMA user_version").fetchone()[0]==2
        run=store.history()[0]
        assert run["input_version_id"] is None
        validate_result_artifact(store.read_artifact(run["id"]))
    assert list(tmp_path.glob("*.v1.*.backup"))
    after={str(p.relative_to(Path(str(path)+".data"))):p.read_bytes() for p in Path(str(path)+".data").rglob("*") if p.is_file()}
    assert before==after


def test_migration_failure_rolls_back_and_keeps_backup(tmp_path,monkeypatch):
    path=copy_v1(tmp_path);statements=ProjectStore._v2_statements()
    monkeypatch.setattr(ProjectStore,"_v2_statements",staticmethod(lambda:statements+("SELECT missing_migration_column",)))
    with pytest.raises(sqlite3.OperationalError):ProjectStore(path)
    with sqlite3.connect(path) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0]==1
        assert db.execute("SELECT name FROM sqlite_master WHERE name='input_versions'").fetchone() is None
    assert list(tmp_path.glob("*.v1.*.backup"))


def test_new_input_versions_link_new_runs_without_relinking_old_runs(tmp_path):
    source=tmp_path/"source.csv";source.write_text("a,b\n1,2\n")
    metadata=inspect_input(source)
    with ProjectStore.create(tmp_path/"new.dpx","New") as store:
        store.attach_source(source,metadata["input_fingerprint"],metadata["schema_fingerprint"],metadata["parse_options"])
        version=store.input_version();run=store.begin_run("audit",metadata["input_fingerprint"])
        assert store.run(run)["input_version_id"]==version["id"]
        assert version["recipe"]==[] and version["snapshot_relative"] is None
