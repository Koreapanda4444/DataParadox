"""Capture the native quality tab after a real isolated full-data check."""
import sys,tempfile,time
from pathlib import Path
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from dataparadox.desktop.app import MainWindow
from dataparadox.desktop.i18n import Preferences


def capture(output):
    app=QApplication.instance() or QApplication([]);output=Path(output);output.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        folder=Path(temporary);source=folder/'quality.csv';source.write_text('name,value,fixed\na,0,x\na,0,x\n b ,-1,x\n,word,x\n')
        w=MainWindow(Preferences(QSettings(str(folder/'ui.ini'),QSettings.Format.IniFormat)));w.prefs.update(language='ko',theme='light');w.resize(1280,900);w.show();w.create_project(folder/'quality.dpx','품질 확인 예제')
        def wait():
            deadline=time.monotonic()+60
            while w.jobs.busy:
                if time.monotonic()>deadline:raise TimeoutError('worker_timeout')
                QTest.qWait(10)
            if w.last_error:raise RuntimeError(w.last_error)
        w.request_import(source);wait();panel=w.pages['data'].qualityPanel;w.pages['data'].tabs.setCurrentWidget(panel);panel.request(True);wait();QTest.qWait(50)
        w.grab().save(str(output/'quality.png'));w.close();QTest.qWait(20)


if __name__=='__main__':capture(sys.argv[1])
