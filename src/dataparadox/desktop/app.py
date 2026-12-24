"""Native Qt Widgets shell. Individual pages are registered without owning engine math."""

import argparse
import sys
from PySide6.QtCore import Qt,Signal
from PySide6.QtGui import QAction,QKeySequence
from PySide6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,
    QLabel,QListWidget,QListWidgetItem,QStackedWidget,QFrame,QStatusBar,QMessageBox)
from . import DESKTOP_VERSION

PAGES=[('home','Projects'),('data','Data workspace'),('setup','Analysis setup'),('run','Run center'),
       ('overview','Results overview'),('evidence','Evidence explorer'),('alternatives','Alternatives'),
       ('coverage','Coverage & validity'),('history','History & reports'),('settings','Settings & help')]


class MainWindow(QMainWindow):
    pageChanged=Signal(str)

    def __init__(self):
        super().__init__()
        self.setObjectName('desktopWindow')
        self.setWindowTitle(f'DataParadox Desktop {DESKTOP_VERSION}')
        self.resize(1360,900);self.setMinimumSize(960,640)
        self.project=None;self.dataset=None;self.artifact=None
        root=QWidget();outer=QVBoxLayout(root);outer.setContentsMargins(0,0,0,0);outer.setSpacing(0)
        header=QFrame();header.setObjectName('header');top=QHBoxLayout(header)
        self.brand=QLabel('DataParadox');self.brand.setObjectName('brand');top.addWidget(self.brand)
        self.context=QLabel('Local statistical conclusion audit');top.addWidget(self.context,1)
        self.versionLabel=QLabel(f'Desktop {DESKTOP_VERSION} · Artifact 1.7');top.addWidget(self.versionLabel)
        outer.addWidget(header)
        body=QHBoxLayout();body.setSpacing(0)
        self.navigation=QListWidget();self.navigation.setObjectName('navigation');self.navigation.setFixedWidth(224)
        self.navigation.setAccessibleName('Application navigation')
        self.stack=QStackedWidget();self.stack.setObjectName('pages');self.pages={}
        for key,title in PAGES:
            item=QListWidgetItem(title);item.setData(Qt.ItemDataRole.UserRole,key);self.navigation.addItem(item)
            page=QWidget();layout=QVBoxLayout(page);layout.setContentsMargins(28,24,28,24)
            label=QLabel(title);label.setObjectName('pageTitle');layout.addWidget(label)
            note=QLabel('Open a project to begin.');note.setObjectName('emptyState');layout.addWidget(note);layout.addStretch()
            self.pages[key]=page;self.stack.addWidget(page)
        body.addWidget(self.navigation);body.addWidget(self.stack,1);outer.addLayout(body,1)
        self.setCentralWidget(root);self.setStatusBar(QStatusBar());self.statusBar().showMessage('Ready · No remote upload')
        self.navigation.currentRowChanged.connect(self._select)
        self.navigation.setCurrentRow(0)
        self.menuBar().addMenu('File').addAction('Exit',self.close,QKeySequence('Ctrl+Q'))
        help_menu=self.menuBar().addMenu('Help');help_menu.addAction('About',self.show_about)

    def _select(self,row):
        if row>=0:
            self.stack.setCurrentIndex(row);self.pageChanged.emit(PAGES[row][0])

    def navigate(self,key):
        self.navigation.setCurrentRow([k for k,_ in PAGES].index(key))

    def replace_page(self,key,page):
        index=[k for k,_ in PAGES].index(key);old=self.pages[key]
        self.stack.removeWidget(old);old.deleteLater();self.stack.insertWidget(index,page);self.pages[key]=page
        self.stack.setCurrentIndex(self.navigation.currentRow())

    def show_about(self):
        QMessageBox.information(self,'DataParadox Desktop',f'Desktop {DESKTOP_VERSION}\nArtifact schema 1.7\nLocal processing. Causality is not established.')


def main(argv=None):
    parser=argparse.ArgumentParser(prog='dataparadox-desktop');parser.add_argument('--version',action='store_true')
    args=parser.parse_args(argv)
    if args.version:print(DESKTOP_VERSION);return 0
    app=QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName('DataParadox Desktop');app.setOrganizationName('DataParadox')
    app.setApplicationVersion(DESKTOP_VERSION)
    window=MainWindow();window.show()
    return app.exec()
