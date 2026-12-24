"""Persistent display/budget/output preferences, local help, and sanitized diagnostics."""

from pathlib import Path
from importlib import metadata
from PySide6.QtWidgets import (QFormLayout,QLineEdit,QHBoxLayout,QFileDialog,QDoubleSpinBox,
                              QSpinBox,QTextBrowser,QTabWidget,QWidget)
from .widgets import Page
from . import DESKTOP_VERSION


class SettingsPage(Page):
    def __init__(self,window):
        super().__init__(window,'settings');form=QFormLayout()
        self.language=self.combo([('language','ko'),('language','en')]);self.language.setItemText(0,'한국어');self.language.setItemText(1,'English')
        self.language.setCurrentIndex(self.language.findData(self.prefs.language));form.addRow(self.label('language'),self.language)
        self.theme=self.combo([('system','system'),('light','light'),('dark','dark')]);self.theme.setCurrentIndex(self.theme.findData(self.prefs.theme));form.addRow(self.label('theme'),self.theme)
        self.scale=QDoubleSpinBox();self.scale.setRange(.85,1.5);self.scale.setSingleStep(.05);self.scale.setValue(self.prefs.scale);form.addRow(self.label('font_scale'),self.scale)
        self.output=QLineEdit(window.settings.output_directory());row=QHBoxLayout();row.addWidget(self.output,1);row.addWidget(self.button('browse',self.browse));form.addRow(self.label('output_directory'),row)
        self.candidates=QSpinBox();self.candidates.setRange(0,1_000_000);self.candidates.setValue(window.settings.budget().get('max_candidates_executed',1000) or 0)
        form.addRow(self.label('candidate_limit'),self.candidates)
        self.seconds=QSpinBox();self.seconds.setRange(0,86400);self.seconds.setValue(int(window.settings.budget().get('time_budget_seconds',60) or 0));form.addRow(self.label('time_budget'),self.seconds)
        self.layout.addLayout(form);self.layout.addWidget(self.button('save',self.save_preferences,True))
        self.guide=QTextBrowser();self.guide.setOpenExternalLinks(False)
        self.guide.setHtml('<h2>DataParadox Desktop</h2><p>1. '+self.prefs.text('new_project')+' → 2. '+self.prefs.text('open_data')+' → 3. '+self.prefs.text('confirm_semantics')+' → 4. '+self.prefs.text('start')+'</p><p>Artifact 1.7 · '+self.prefs.state('not_established')+'</p>')
        self.layout.addWidget(self.guide,1)
        self.about=QTextBrowser();self.about.setMaximumHeight(150)
        lines=[f'DataParadox Desktop {DESKTOP_VERSION}','Engine '+__import__('dataparadox').__version__,'Project source license: not specified by owner.']
        for package in ('PySide6','pyqtgraph','polars','pydantic','scipy','numpy','jsonschema','PyYAML','typer','rich','tzdata'):
            dist=metadata.distribution(package);license=dist.metadata.get('License-Expression') or dist.metadata.get('License') or 'See bundled third-party notices'
            lines.append(f'{package} {dist.version}: {license[:160]}')
        from importlib.resources import files
        info=files('dataparadox.desktop').joinpath('assets','build-info.json')
        if info.is_file():lines.append(info.read_text(encoding='utf-8'))
        self.about.setPlainText('\n'.join(lines));self.layout.addWidget(self.about)
        self.layout.addWidget(self.button('export_log',self.export_log));self.load_guide()
        self.layout.addWidget(self.button('licenses',self.show_notices))

    def load_guide(self):
        from importlib.resources import files
        self.guide.setMarkdown(files('dataparadox.desktop').joinpath('assets','guide.'+self.prefs.language+'.md').read_text(encoding='utf-8'))

    def show_notices(self):
        from importlib.resources import files
        self.guide.setMarkdown(files('dataparadox.desktop').joinpath('assets','notices.md').read_text(encoding='utf-8'))

    def browse(self):
        folder=QFileDialog.getExistingDirectory(self,self.prefs.text('output_directory'),self.output.text())
        if folder:self.output.setText(folder)

    def save_preferences(self):
        self.window.settings.set_output_directory(self.output.text())
        self.window.settings.set_budget({'max_candidates_executed':self.candidates.value(),'time_budget_seconds':self.seconds.value()})
        self.prefs.update(language=self.language.currentData(),theme=self.theme.currentData(),scale=self.scale.value())

    def retranslate(self):
        super().retranslate()
        if hasattr(self,'language'):
            self.language.setItemText(0,'한국어');self.language.setItemText(1,'English');self.load_guide()

    def export_log(self):
        path,_=QFileDialog.getSaveFileName(self,self.prefs.text('export_log'),str(Path(self.window.settings.output_directory())/'diagnostics.json'),'JSON (*.json)')
        if path:
            try:self.window.diagnostic_log.export(path)
            except (OSError,ValueError):self.window.show_error('export_failed')
