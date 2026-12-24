"""Project home and reusable samples; original data is referenced by default."""

from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout,QListWidget,QListWidgetItem,QFileDialog,QInputDialog
from .widgets import Page
from .projects import ProjectStore


class HomePage(Page):
    def __init__(self,window):
        super().__init__(window,'home')
        self.intro=self.label('tagline');self.layout.addWidget(self.intro)
        buttons=QHBoxLayout();self.newButton=self.button('new_project',self.create_dialog,True)
        self.openButton=self.button('open_project',self.open_dialog);self.sampleButton=self.button('sample',self.sample_dialog)
        for b in (self.newButton,self.openButton,self.sampleButton):buttons.addWidget(b)
        buttons.addStretch();self.layout.addLayout(buttons);self.layout.addWidget(self.label('recent'))
        self.recentList=QListWidget();self.recentList.setAccessibleName(self.prefs.text('recent'));self.layout.addWidget(self.recentList,1)
        self.recentList.itemDoubleClicked.connect(lambda item:window.open_project(item.data(Qt.ItemDataRole.UserRole)))
        self.refresh()

    def refresh(self):
        self.recentList.clear()
        for path in self.window.settings.recent():
            try:
                with ProjectStore(path,migrate=False,check_integrity=False) as project:
                    name=project.get('name');updated=project.get('updated_at');source=project.source();last=project.history(1)
                state=self.prefs.state(last[0]['status']) if last else self.prefs.state('not_run')
                text=name+' · '+state+'\n'+str(updated)+' · '+self.prefs.text('reference_pending')+'\n'+path
            except (ValueError,OSError,Exception) as exc:text=self.prefs.text('missing')+' · '+Path(path).name
            item=QListWidgetItem(text);item.setData(Qt.ItemDataRole.UserRole,path);self.recentList.addItem(item)

    def create_dialog(self):
        name,ok=QInputDialog.getText(self,self.prefs.text('new_project'),self.prefs.text('project_name'))
        if not ok or not name.strip():return
        path,_=QFileDialog.getSaveFileName(self,self.prefs.text('project_location'),str(Path(self.window.settings.output_directory())/(name+'.dpx')),'DataParadox project (*.dpx)')
        if path:self.window.create_project(path if path.lower().endswith('.dpx') else path+'.dpx',name)

    def open_dialog(self):
        path,_=QFileDialog.getOpenFileName(self,self.prefs.text('open_project'),self.window.settings.output_directory(),'DataParadox project (*.dpx)')
        if path:self.window.open_project(path)

    def sample_dialog(self):
        path,_=QFileDialog.getSaveFileName(self,self.prefs.text('sample'),str(Path(self.window.settings.output_directory())/'Simpson sample.dpx'),'DataParadox project (*.dpx)')
        if path:self.window.load_sample_project(path if path.endswith('.dpx') else path+'.dpx')
