"""Typed, native forms for every specialized core analysis, with editable scenario tables."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QWidget,QFormLayout,QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox,QCheckBox,QGroupBox,
 QVBoxLayout,QHBoxLayout,QTableWidget,QTableWidgetItem,QScrollArea,QLabel,QFileDialog,QDialog,QDialogButtonBox,QPushButton)
from dataparadox.configuration import load_config,save_config
from .widgets import Page
from .filters import FilterEditor

MODES=['audit','scan','time_windows','aggregation','trend','missingness','small_sample','conditional','influence','ranking','multiple_testing']


class AdvancedEditor(Page):
    def __init__(self,window):
        super().__init__(window);self.metadata=None;self.mode='time_windows';self.controls={};self.controlDefaults={};self.panels={};self.scenario_filters={}
        scroll=QScrollArea();scroll.setWidgetResizable(True);body=QWidget();self.body=QVBoxLayout(body)
        self.timePanel,self.timeForm=self.panel('time_windows','windows')
        for key,kind,default in [('time_column','column',''),('input_timezone','text','Asia/Seoul'),('baseline_start','text','2026-01-01'),('baseline_end_exclusive','text','2027-01-01'),('minimum_window_days','number',1),('minimum_support','text','1')]:self.add(self.timeForm,'time',key,kind,default)
        self.add(self.timeForm,'time','missing_time_policy','choice',['defer','complete_case_with_accounting'])
        self.windows=self.grid(['window_id','start','end_exclusive'],[['window_1','2026-01-01','2026-02-01']]);self.timeForm.addRow(self.windows)
        self.windowActions=self.grid_actions(self.windows);self.timeForm.addRow(self.windowActions)
        self.frequency=QLineEdit('day,week,month');self.timeForm.addRow(QLabel('day / week / month'),self.frequency)
        self.temporalFilters=FilterEditor(self.prefs);self.timeForm.addRow(self.label('baseline_filters'),self.temporalFilters)
        trend,form=self.panel('trend','advanced')
        for key,kind,default in [('time_column','column',''),('input_timezone','text','Asia/Seoul'),('x_column','column',''),('y_column','column',''),('minimum_observations','integer',8),('require_regular_time','boolean',True),('correlation_reduction_threshold','number',.3)]:self.add(form,'trend',key,kind,default)
        self.add(form,'trend','missing_policy','choice',['defer','complete_case_with_accounting'])
        missing,form=self.panel('missingness','complete_case')
        self.missingGrid=self.grid(['scenario_id','complete_case_columns'],[['scenario_1','']]);form.addRow(self.missingGrid);form.addRow(self.grid_actions(self.missingGrid))
        self.editScenario=QPushButton(self.prefs.text('baseline_filters'));self.editScenario.clicked.connect(self.edit_scenario_filters);form.addRow(self.editScenario)
        self.baselineFilters=FilterEditor(self.prefs);form.addRow(self.label('baseline_filters'),self.baselineFilters)
        small,form=self.panel('small_sample','support')
        self.add(form,'small','split_column','column','');self.add(form,'small','warning_below','integer',30)
        conditional,form=self.panel('conditional','definition')
        for key,kind,default in [('event_a_column','column',''),('event_b_column','column',''),('event_a_positive_label','text','1'),('event_a_negative_label','text','0'),('event_b_positive_label','text','1'),('event_b_negative_label','text','0'),('event_a_definition','text',''),('event_b_definition','text',''),('observation_unit','text',''),('count_column','column',''),('semantics_confirmed','boolean',False)]:self.add(form,'conditional',key,kind,default)
        ranking,form=self.panel('ranking','scenario')
        self.rankGrid=self.grid(['entity','baseline','scenario_1'],[['A','0','0'],['B','0','0']]);form.addRow(self.rankGrid);form.addRow(self.grid_actions(self.rankGrid))
        addScenario=self.button('add_window',self.add_rank_scenario);form.addRow(addScenario)
        self.add(form,'ranking','post_hoc','boolean',True)
        testing,form=self.panel('multiple_testing','validation')
        self.testGrid=self.grid(['test_id','pvalue'],[['test_1','0.05']]);form.addRow(self.testGrid);form.addRow(self.grid_actions(self.testGrid))
        self.add(form,'testing','method','choice',['holm','bh']);self.add(form,'testing','predeclared','boolean',False)
        self.note=QLabel(self.prefs.state('not_validated'));self.note.setWordWrap(True);self.body.addWidget(self.note);self.body.addStretch()
        scroll.setWidget(body);self.layout.addWidget(scroll,1)
        buttons=QHBoxLayout();buttons.addWidget(self.button('import_config',self.import_dialog));buttons.addWidget(self.button('export_config',self.export_dialog));self.layout.addLayout(buttons)
        self.set_mode(self.mode)

    def panel(self,key,label):
        group=QGroupBox(self.prefs.text(label));form=QFormLayout(group);self.panels[key]=group;self.body.addWidget(group);return group,form

    def add(self,form,group,key,kind,default):
        if kind=='column':widget=QComboBox();widget.addItem('—',None)
        elif kind=='choice':widget=QComboBox();[widget.addItem(str(value),value) for value in default]
        elif kind=='boolean':widget=QCheckBox();widget.setChecked(bool(default))
        elif kind=='integer':widget=QSpinBox();widget.setRange(1,1_000_000);widget.setValue(int(default))
        elif kind=='number':widget=QDoubleSpinBox();widget.setRange(0,1_000_000);widget.setDecimals(6);widget.setValue(float(default))
        else:widget=QLineEdit(str(default))
        widget.setAccessibleName(self.prefs.text(key));self.controls[(group,key)]=(widget,kind);self.controlDefaults[(group,key)]=default;form.addRow(self.label(key),widget)
        return widget

    @staticmethod
    def grid(headers,rows):
        table=QTableWidget(0,len(headers));table.setProperty('initial_headers',headers);table.setProperty('initial_rows',rows);table.setHorizontalHeaderLabels(headers);table.setMinimumHeight(120);table.setMaximumHeight(210)
        for values in rows:
            row=table.rowCount();table.insertRow(row)
            for column,value in enumerate(values):table.setItem(row,column,QTableWidgetItem(str(value)))
        return table

    def grid_actions(self,table):
        container=QWidget();layout=QHBoxLayout(container);layout.setContentsMargins(0,0,0,0)
        def add():
            row=table.rowCount();table.insertRow(row)
            for column in range(table.columnCount()):table.setItem(row,column,QTableWidgetItem(''))
        layout.addWidget(self.button('add_window',add));layout.addWidget(self.button('remove',lambda:table.removeRow(table.currentRow()) if table.currentRow()>=0 else None));layout.addStretch();return container

    def set_mode(self,mode):
        self.mode=mode
        for key,panel in self.panels.items():panel.setVisible(key==mode or (key=='time_windows' and mode=='aggregation'))
        self.windows.setVisible(mode=='time_windows');self.windowActions.setVisible(mode=='time_windows');self.frequency.setVisible(mode=='aggregation')
        self.note.setText(self.prefs.state('not_validated')+' · '+self.prefs.state('not_established'))

    def clear_input(self):
        self.metadata=None;self.scenario_filters={};self.frequency.setText('day,week,month')
        for field,(widget,kind) in self.controls.items():
            default=self.controlDefaults[field]
            if kind=='column':widget.clear();widget.addItem('—',None)
            elif kind=='choice':widget.setCurrentIndex(0)
            elif kind=='boolean':widget.setChecked(default)
            elif kind in ('integer','number'):widget.setValue(default)
            else:widget.setText(str(default))
        for table in (self.windows,self.missingGrid,self.rankGrid,self.testGrid):
            headers=table.property('initial_headers');rows=table.property('initial_rows');table.setRowCount(0);table.setColumnCount(len(headers));table.setHorizontalHeaderLabels(headers)
            for values in rows:
                row=table.rowCount();table.insertRow(row)
                for column,value in enumerate(values):table.setItem(row,column,QTableWidgetItem(str(value)))
        for editor in (self.baselineFilters,self.temporalFilters):editor.set_columns([]);editor.load_filters([])
        self.set_mode('audit')

    def set_dataset(self,metadata):
        self.metadata=metadata
        for widget,kind in self.controls.values():
            if kind=='column':
                old=widget.currentData();widget.clear();widget.addItem('—',None)
                for column in metadata['columns']:widget.addItem(column,column)
                widget.setCurrentIndex(max(0,widget.findData(old)))
        self.baselineFilters.set_columns(metadata['columns']);self.temporalFilters.set_columns(metadata['columns'])
        previous,_=self.window.project.configuration('advanced') if self.window.project else (None,False)
        if previous:self.load_definition(previous['mode'],previous['configuration'])

    def values(self,group):
        result={}
        for (section,key),(widget,kind) in self.controls.items():
            if section!=group:continue
            result[key]=(widget.currentData() if kind in ('column','choice') else widget.isChecked() if kind=='boolean' else widget.value() if kind in ('integer','number') else widget.text().strip())
        return result

    @staticmethod
    def rows(table):
        return [[table.item(row,column).text().strip() if table.item(row,column) else '' for column in range(table.columnCount())] for row in range(table.rowCount())]

    def configuration(self,mode=None):
        mode=mode or self.mode
        if mode in ('time_windows','aggregation'):
            config=self.values('time');config['baseline_population_filters']=self.temporalFilters.filters();config['windows']=[dict(zip(['window_id','start','end_exclusive'],row)) for row in self.rows(self.windows)] if mode=='time_windows' else []
            return config if mode=='time_windows' else {'temporal_spec':config,'frequencies':[s.strip() for s in self.frequency.text().split(',') if s.strip()]}
        if mode=='trend':return self.values('trend')
        if mode=='missingness':return {'scenarios':[{'scenario_id':row[0],'complete_case_columns':[s.strip() for s in row[1].split(',') if s.strip()],
                                      'filters':self.scenario_filters.get(row[0],[])} for row in self.rows(self.missingGrid)],'baseline_filters':self.baselineFilters.filters()}
        if mode=='small_sample':return self.values('small')
        if mode=='conditional':return self.values('conditional')
        if mode=='influence':return {}
        if mode=='ranking':
            rows=self.rows(self.rankGrid);headers=[self.rankGrid.horizontalHeaderItem(c).text() for c in range(self.rankGrid.columnCount())]
            if len({row[0] for row in rows})!=len(rows):raise ValueError('duplicate_ranking_entity')
            return {'baseline':{row[0]:float(row[1]) for row in rows},'scenarios':{headers[column]:{row[0]:float(row[column]) for row in rows} for column in range(2,len(headers))},**self.values('ranking')}
        if mode=='multiple_testing':
            tests=[{'test_id':row[0],'pvalue':float(row[1])} for row in self.rows(self.testGrid)]
            return {'tests':tests,'declared_ids':[t['test_id'] for t in tests],**self.values('testing')}
        return {}

    def edit_scenario_filters(self):
        row=max(0,self.missingGrid.currentRow());identifier=self.missingGrid.item(row,0).text() if self.missingGrid.item(row,0) else ''
        if not identifier:return
        dialog=QDialog(self);dialog.setWindowTitle(self.prefs.text('baseline_filters'));layout=QVBoxLayout(dialog)
        editor=FilterEditor(self.prefs);editor.set_columns(self.metadata['columns'] if self.metadata else []);editor.load_filters(self.scenario_filters.get(identifier,[]));layout.addWidget(editor)
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel);buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject);layout.addWidget(buttons)
        if dialog.exec():self.scenario_filters[identifier]=editor.filters()

    def add_rank_scenario(self):
        column=self.rankGrid.columnCount();self.rankGrid.insertColumn(column);self.rankGrid.setHorizontalHeaderItem(column,QTableWidgetItem(f'scenario_{column-1}'))
        for row in range(self.rankGrid.rowCount()):self.rankGrid.setItem(row,column,QTableWidgetItem('0'))

    def load_definition(self,mode,config):
        self.set_mode(mode);groups={'trend':'trend','small_sample':'small','conditional':'conditional','ranking':'ranking','multiple_testing':'testing'}
        values=config.get('temporal_spec',config) if mode in ('time_windows','aggregation') else config
        group='time' if mode in ('time_windows','aggregation') else groups.get(mode)
        for (section,key),(widget,kind) in self.controls.items():
            if section!=group or key not in values:continue
            value=values[key]
            if kind in ('column','choice'):widget.setCurrentIndex(max(0,widget.findData(value)))
            elif kind=='boolean':widget.setChecked(bool(value))
            elif kind in ('integer','number'):widget.setValue(value)
            else:widget.setText(str(value))
        def fill(table,rows):
            table.setRowCount(len(rows))
            for row,values in enumerate(rows):
                for col,value in enumerate(values):table.setItem(row,col,QTableWidgetItem(str(value)))
        if mode in ('time_windows','aggregation'):self.temporalFilters.load_filters(values.get('baseline_population_filters',[]))
        if mode=='time_windows':fill(self.windows,[[w['window_id'],w['start'],w['end_exclusive']] for w in config.get('windows',[])])
        if mode=='aggregation':self.frequency.setText(','.join(config['frequencies']))
        if mode=='missingness':
            fill(self.missingGrid,[[s['scenario_id'],','.join(s['complete_case_columns'])] for s in config['scenarios']]);self.scenario_filters={s['scenario_id']:s.get('filters',[]) for s in config['scenarios']};self.baselineFilters.load_filters(config.get('baseline_filters',[]))
        if mode=='ranking':
            headers=['entity','baseline',*config['scenarios']];self.rankGrid.setColumnCount(len(headers));self.rankGrid.setHorizontalHeaderLabels(headers)
            fill(self.rankGrid,[[name,config['baseline'][name],*[values[name] for values in config['scenarios'].values()]] for name in config['baseline']])
        if mode=='multiple_testing':fill(self.testGrid,[[test['test_id'],test['pvalue']] for test in config['tests']])

    def import_dialog(self):
        path,_=QFileDialog.getOpenFileName(self,self.prefs.text('import_config'),'','Configuration (*.json *.yaml *.yml)')
        if path:
            try:
                config=load_config(path);self.load_definition(config['mode'],config['configuration'])
            except Exception as exc:self.window.show_error(type(exc).__name__)

    def export_dialog(self):
        path,_=QFileDialog.getSaveFileName(self,self.prefs.text('export_config'),'analysis.yaml','YAML (*.yaml);;JSON (*.json)')
        if path:
            try:save_config(path,{'mode':self.mode,'configuration':self.configuration()})
            except Exception as exc:self.window.show_error(type(exc).__name__)
