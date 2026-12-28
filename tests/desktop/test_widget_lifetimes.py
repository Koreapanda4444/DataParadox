"""Native model lifetime contract across window destruction and queued events."""
import gc
from PySide6.QtCore import QSettings,QCoreApplication,QEvent
from PySide6.QtWidgets import QTableView
from dataparadox.desktop.app import MainWindow
from dataparadox.desktop.i18n import Preferences
from dataparadox.desktop.models import ReadOnlyTableModel


def test_closing_detaches_virtual_models_before_native_views_are_deleted(qapp,tmp_path):
    for index in range(4):
        w=MainWindow(Preferences(QSettings(str(tmp_path/f"{index}.ini"),QSettings.Format.IniFormat)))
        w.show();qapp.processEvents()
        tables=[table for table in w.findChildren(QTableView) if isinstance(table.model(),ReadOnlyTableModel)]
        assert tables
        w.close()
        assert all(table.model() is None for table in tables)
        assert len(w._closing_models)==len(tables)
        w.deleteLater();del tables,w;gc.collect()
        QCoreApplication.sendPostedEvents(None,QEvent.Type.DeferredDelete)
        qapp.processEvents();gc.collect()
