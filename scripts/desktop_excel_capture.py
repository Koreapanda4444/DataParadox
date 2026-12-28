"""Capture the real XLSX preview using the same isolated jobs as the GUI."""
import csv,json,sys,tempfile,time
from pathlib import Path
from openpyxl import Workbook
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from dataparadox.desktop.app import MainWindow
from dataparadox.desktop.i18n import Preferences


def capture(output):
    root=Path(__file__).resolve().parents[1];output=Path(output);output.mkdir(parents=True,exist_ok=True)
    app=QApplication.instance() or QApplication([])
    with tempfile.TemporaryDirectory() as folder:
        folder=Path(folder);source=folder/"simpson.xlsx";book=Workbook();sheet=book.active;sheet.title="Sample"
        with (root/"examples/simpson.csv").open() as stream:
            for index,row in enumerate(csv.reader(stream)):
                sheet.append(row if index==0 else [int(value) if value.isdigit() else value for value in row])
        book.save(source);book.close()
        w=MainWindow(Preferences(QSettings(str(folder/"ui.ini"),QSettings.Format.IniFormat)));w.prefs.update(language="ko",theme="light")
        w.resize(1280,900);w.show();w.create_project(folder/"sample.dpx","Excel sample")
        def wait():
            deadline=time.monotonic()+60
            while w.jobs.busy:
                if time.monotonic()>deadline:raise TimeoutError("capture_worker_timeout")
                QTest.qWait(10)
            if w.last_error:raise RuntimeError(w.last_error)
        w.request_import(source);wait();panel=w.pages["data"].excelPanel;panel.request_preview();wait()
        assert panel.last_preview["ready_for_approval"] and w.dataset is None
        QTest.qWait(50);w.grab().save(str(output/"excel-preview.png"))
        (output/"excel-preview.json").write_text(json.dumps({"platform":app.platformName(),"size":[w.width(),w.height()],
            "preview_top":panel.table.mapTo(w,panel.table.rect().topLeft()).y(),"panel_size":[panel.width(),panel.height()],"sample_rows":panel.last_preview["sample_rows"],"full_validation":False,"active_input_unchanged":w.project.source() is None},indent=2))
        w.close();QTest.qWait(20)


if __name__=="__main__":capture(sys.argv[1])
