"""Repeatable native captures with synthetic input; no image manipulation."""
import argparse
import json
import tempfile
from pathlib import Path
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QLabel
from PySide6.QtTest import QTest
from dataparadox.desktop.app import MainWindow, PAGES
from dataparadox.desktop.i18n import Preferences
from dataparadox.desktop.inputs import inspect_input
from dataparadox.desktop.preview import query_page
from dataparadox.engine import audit
from dataparadox.configuration import load_config


def capture(output, language="ko", width=1280, height=900):
    app = QApplication.instance() or QApplication([])
    root = Path(__file__).resolve().parents[1]
    output = Path(output); output.mkdir(parents=True, exist_ok=True)
    observations = []
    with tempfile.TemporaryDirectory() as folder:
        prefs = Preferences(QSettings(folder + "/ui.ini", QSettings.Format.IniFormat))
        prefs.update(language=language, theme="light", scale=1.0)
        w = MainWindow(prefs)
        w.request_import = lambda path, options=None, **kw: w.accept_input(inspect_input(path, options))
        w.request_preview = lambda payload: w.pages["data"].apply_page(query_page(payload))
        w.load_sample_project(Path(folder) / "sample.dpx")
        metric = load_config(root / "examples/metric.yaml")
        base = load_config(root / "examples/claim_m010.yaml")
        base["allowed_transformations"] = ["stratify"]
        for threshold, suffix in (("0", "m0"), ("0.05", "m005"), ("0.10", "m010")):
            claim = dict(base, minimum_effect=threshold)
            w.display_artifact(audit(root / "examples/simpson.csv", metric, claim))
            page = w.pages["evidence"]
            page.sensitivity_confirmed = True; page.sensitive.setChecked(True)
            w.resize(width, height); w.show()
            for key, _ in PAGES:
                if suffix != "m0" and key not in ("overview", "alternatives"): continue
                w.navigate(key); QTest.qWait(60)
                name = key + ("-" + suffix if key in ("overview", "alternatives") else "")
                w.grab().save(str(output / (name + ".png")))
                observations.append({"page": key, "threshold": threshold, "size": [w.width(), w.height()],
                    "visible_text": [label.text() for label in w.pages[key].findChildren(QLabel) if label.isVisible()]})
        w.close(); QTest.qWait(20)
    (output / "capture.json").write_text(json.dumps({"language": language, "platform": app.platformName(),
        "device_pixel_ratio": app.devicePixelRatio(), "states": observations}, ensure_ascii=False, indent=2))
    return observations


if __name__ == "__main__":
    parser = argparse.ArgumentParser(); parser.add_argument("output"); parser.add_argument("--language", default="ko")
    parser.add_argument("--width", type=int, default=1280); parser.add_argument("--height", type=int, default=900)
    args = parser.parse_args(); capture(args.output, args.language, args.width, args.height)
