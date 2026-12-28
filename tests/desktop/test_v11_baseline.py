"""Compatibility contracts captured from the unmodified 1.0 source."""
import hashlib
import shutil
import sqlite3
from pathlib import Path
from dataparadox.desktop.projects import ProjectStore
from dataparadox.desktop.services import validate_result_artifact
import json

ROOT = Path(__file__).parents[2]
FIXTURES = ROOT / "tests/fixtures/desktop-v1"


def test_actual_v1_project_preserves_canonical_bytes(tmp_path):
    path = tmp_path / "baseline.dpx"
    shutil.copyfile(FIXTURES / "baseline.dpx", path)
    before = (FIXTURES / "audit.json").read_bytes()
    assert sqlite3.connect(path).execute("PRAGMA user_version").fetchone()[0] == 1
    with ProjectStore(path) as project:
        assert project.get("name") == "Synthetic Desktop 1.0 baseline"
        assert project.configuration("metric")[0]["metric_id"] == "admission_rate"
    validate_result_artifact(json.loads(before))
    assert hashlib.sha256(before).hexdigest() == json.loads((FIXTURES / "manifest.json").read_text())["artifact_sha256"]
