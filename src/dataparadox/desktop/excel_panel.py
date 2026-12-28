"""Native workbook selection, positional header mapping and bounded preview."""
from PySide6.QtCore import Qt,QSignalBlocker
from PySide6.QtWidgets import QFormLayout,QHBoxLayout,QLabel,QSpinBox,QComboBox,QCheckBox,QTableView,QTableWidget,QTableWidgetItem,QAbstractItemView,QGridLayout,QToolButton,QWidget,QMessageBox
from .widgets import Page,configure_table
from .models import PreviewTableModel

TYPES=("string","integer","float","boolean","date")


class ExcelPanel(Page):
    def __init__(self,window):
        super().__init__(window);self.layout.setContentsMargins(12,12,12,12)
        self.metadata=None;self.last_preview=None;self.loading=False;self.name_edits=set();self.type_combos={}
        self.note=self.label("excel_no_source");self.layout.addWidget(self.note)
        form=QFormLayout();form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.sheet=QComboBox();form.addRow(self.label("excel_sheet"),self.sheet)
        self.controls={};self.range_box=QWidget();grid=QGridLayout(self.range_box);grid.setContentsMargins(0,0,0,0)
        for index,(key,default,maximum) in enumerate((("header_row",1,1048576),("first_data_row",0,1048576),("last_row",0,1048576),("first_column",1,16384),("last_column",0,16384),("preview_column_offset",0,255))):
            widget=QSpinBox();widget.setRange(1 if key in ("header_row","first_column") else 0,maximum);widget.setValue(default)
            if widget.minimum()==0:widget.setSpecialValueText(self.prefs.text("automatic"))
            self.controls[key]=widget;label=self.label("excel."+key);label.setBuddy(widget);widget.setAccessibleName(label.text());grid.addWidget(label,index//2,(index%2)*2);grid.addWidget(widget,index//2,(index%2)*2+1)
            reset=key in ("header_row","first_column","last_column")
            widget.valueChanged.connect(lambda value,reset=reset:self.invalidate(clear_mapping=reset))
        self.skip_empty=QCheckBox(self.prefs.text("excel_skip_empty"));self.skip_empty.setChecked(True);self.bindings.append((self.skip_empty,"excel_skip_empty","setText"));form.addRow(self.skip_empty)
        self.layout.addLayout(form);self.range_summary=QLabel();self.range_summary.setWordWrap(True);self.layout.addWidget(self.range_summary)
        self.range_toggle=QToolButton();self.range_toggle.setCheckable(True);self.range_toggle.setText(self.prefs.text("excel_range_options"));self.range_toggle.toggled.connect(self.range_box.setVisible);self.layout.addWidget(self.range_toggle);self.layout.addWidget(self.range_box);self.range_box.hide()
        self.mapping=QTableWidget(0,5);configure_table(self.mapping);self.mapping.setEditTriggers(QAbstractItemView.EditTrigger.DoubleClicked|QAbstractItemView.EditTrigger.EditKeyPressed)
        self.mapping.setMaximumHeight(190);self.mapping.cellChanged.connect(self.mapping_changed);self.mapping_toggle=QToolButton();self.mapping_toggle.setCheckable(True);self.mapping_toggle.setText(self.prefs.text("excel_columns"));self.mapping_toggle.toggled.connect(self.mapping.setVisible);self.layout.addWidget(self.mapping_toggle);self.layout.addWidget(self.mapping);self.mapping.hide()
        self.mapping_confirm=QCheckBox(self.prefs.text("excel_confirm_mapping"));self.bindings.append((self.mapping_confirm,"excel_confirm_mapping","setText"));self.layout.addWidget(self.mapping_confirm)
        self.mapping_confirm.toggled.connect(lambda:self.invalidate(clear_mapping=False,reset_confirmation=False))
        row=QHBoxLayout();self.preview_button=self.button("excel_preview",self.request_preview,True);row.addWidget(self.preview_button)
        self.commit_button=self.button("excel_commit",self.request_commit,True);row.addWidget(self.commit_button)
        self.cancel_button=self.button("cancel",lambda:window.jobs.cancel());row.addWidget(self.cancel_button);self.layout.addLayout(row)
        self.table=QTableView();configure_table(self.table);self.model=PreviewTableModel(parent=self.table);self.table.setModel(self.model);self.table.setMinimumHeight(160);self.table.setMaximumHeight(240);self.layout.addWidget(self.table)
        self.summary=QLabel();self.summary.setWordWrap(True);self.layout.insertWidget(self.layout.indexOf(self.table),self.summary);self.layout.addStretch(1)
        self.sheet.currentIndexChanged.connect(lambda:self.invalidate(clear_mapping=True));self.skip_empty.toggled.connect(lambda:self.invalidate())
        self.clear();self.retranslate()

    def clear(self):
        self.loading=True;self.metadata=None;self.last_preview=None;self.sheet.clear();self.mapping.setRowCount(0);self.type_combos={};self.name_edits=set()
        for key,widget in self.controls.items():
            block=QSignalBlocker(widget);widget.setValue(1 if key in ("header_row","first_column") else 0);del block
        self.model.replace([],[]);self.mapping_confirm.setChecked(False);self.mapping_confirm.hide();self.range_toggle.setChecked(False);self.range_box.hide();self.mapping_toggle.setChecked(False);self.mapping.hide();self.last_error_code=None;self.summary.clear();self.note.setText(self.prefs.text("excel_no_source"));self.loading=False
        self.render_range();self.set_busy(False)

    def render_range(self):
        auto=self.prefs.text("excel_end")
        self.range_summary.setText(self.prefs.text("excel_range_summary",header=self.controls["header_row"].value(),first=self.controls["first_data_row"].value() or self.controls["header_row"].value()+1,last=self.controls["last_row"].value() or auto,left=self.controls["first_column"].value(),right=self.controls["last_column"].value() or auto))

    def invalidate(self,*args,clear_mapping=False,reset_confirmation=True):
        if self.loading:return
        self.last_preview=None;self.last_error_code=None;self.render_range()
        if clear_mapping:
            self.loading=True;self.mapping.setRowCount(0);self.type_combos={};self.name_edits=set();self.loading=False
        if reset_confirmation:
            block=QSignalBlocker(self.mapping_confirm);self.mapping_confirm.setChecked(False);del block
        self.summary.setText(self.prefs.text("excel_preview_required"))
        if hasattr(self,"commit_button"):self.commit_button.setEnabled(False)

    def mapping_changed(self,row,column):
        if self.loading:return
        if column==2:self.name_edits.add(int(self.mapping.item(row,0).text()))
        self.invalidate()

    def accept_metadata(self,metadata):
        self.clear();self.metadata=metadata;self.loading=True
        for sheet in metadata["sheets"]:
            self.sheet.addItem(sheet["name"]+(" · "+self.prefs.text("excel_hidden") if sheet["state"]!="visible" else ""),sheet["name"])
        self.sheet.setCurrentIndex(self.sheet.findData(metadata.get("suggested_sheet")))
        self.loading=False;self.note.setText(self.prefs.text("excel_pending",name=__import__("pathlib").Path(metadata["source_path"]).name));self.set_busy(False)

    def selection(self):
        if not self.metadata or not self.sheet.currentData():raise ValueError("workbook_sheet_not_found")
        values={key:widget.value() for key,widget in self.controls.items()}
        for key in ("first_data_row","last_row","last_column"):values[key]=values[key] or None
        names={};types={}
        for row in range(self.mapping.rowCount()):
            position=int(self.mapping.item(row,0).text());name=self.mapping.item(row,2).text()
            if self.mapping_confirm.isChecked() or position in self.name_edits:names[str(position)]=name
            types[name]=self.type_combos[position].currentData()
        return {"source_path":self.metadata["source_path"],"input_fingerprint":self.metadata["input_fingerprint"],"sheet":self.sheet.currentData(),
            **values,"column_names":names,"column_types":types,"skip_empty_rows":self.skip_empty.isChecked()}

    def request_preview(self):
        if self.window.jobs.busy:return
        try:
            payload=self.selection();self.invalidate(reset_confirmation=False)
            self.window.jobs.start("excel_preview",payload)
        except ValueError:self.show_failure("workbook_invalid_selection")

    def request_commit(self):
        if self.window.jobs.busy or not self.last_preview or not self.last_preview["ready_for_approval"]:return
        project=self.window.project
        if not project:return
        preview=self.last_preview
        message=self.prefs.text("excel_copy_consent",destination=str(project.data_dir/"inputs"),size=self.metadata.get("source_size_bytes",self.metadata.get("size_bytes","—")))
        if QMessageBox.question(self,self.prefs.text("excel_commit"),message,QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)!=QMessageBox.StandardButton.Yes:return
        self.window.jobs.start("excel_commit",self.selection()|{"approved":True,"preview_fingerprint":preview["preview_fingerprint"],"expected_active_version":project.get("active_input_version_id")},project_path=str(project.path))

    def accept_preview(self,preview):
        if not self.metadata or preview["input_fingerprint"]!=self.metadata["input_fingerprint"]:return
        self.loading=True;self.last_preview=preview;self.mapping.setRowCount(len(preview["columns"]));self.type_combos={}
        for row,column in enumerate(preview["columns"]):
            values=[column["position"],column["source_header"],column["name"],", ".join(self.prefs.text("type."+kind) for kind in column["observed_types"])]
            for index,value in enumerate(values):
                item=QTableWidgetItem(str(value));item.setToolTip(str(value))
                if index!=2:item.setFlags(item.flags()&~Qt.ItemFlag.ItemIsEditable)
                self.mapping.setItem(row,index,item)
            choice=QComboBox()
            for kind in TYPES:choice.addItem(self.prefs.text("type."+kind),kind)
            choice.setCurrentIndex(choice.findData(column["selected_type"]));choice.setAccessibleName(self.prefs.text("excel_target_type")+" · "+column["name"])
            choice.currentIndexChanged.connect(lambda:self.invalidate());self.mapping.setCellWidget(row,4,choice);self.type_combos[column["position"]]=choice
        self.model.apply_page({"columns":preview["display_columns"],"rows":preview["rows"]})
        self.mapping_confirm.setVisible(preview["mapping_required"])
        if preview["mapping_required"]:self.mapping_toggle.setChecked(True)
        self.render_summary(preview)
        self.loading=False;self.set_busy(False)

    def render_summary(self,preview):
        self.summary.setText(self.prefs.text("excel_sample",rows=preview["sample_rows"],shown=preview["shown_columns"],total=preview["total_columns"])+"\n"+
            " · ".join(self.prefs.text("excel_warning."+key) for key in preview["warnings"])+
            ("\n"+self.prefs.text("excel_mapping_required") if preview["mapping_required"] else ""))

    def set_busy(self,busy):
        ready=self.metadata is not None and self.sheet.currentData() is not None
        self.preview_button.setEnabled(ready and not busy);self.cancel_button.setEnabled(busy)
        for widget in (self.sheet,self.mapping,self.mapping_confirm,self.skip_empty,self.range_toggle,*self.controls.values()):widget.setEnabled(not busy)
        if hasattr(self,"commit_button"):self.commit_button.setEnabled(not busy and bool(self.last_preview and self.last_preview["ready_for_approval"]))

    def show_failure(self,code):
        self.last_error_code=code
        from .i18n import STRINGS
        self.summary.setText(self.prefs.text("error."+code) if "error."+code in STRINGS else self.prefs.text("error"))
        self.last_preview=None;self.set_busy(False)

    def retranslate(self):
        super().retranslate()
        if not hasattr(self,"mapping"):return
        block_mapping=QSignalBlocker(self.mapping)
        self.mapping.setHorizontalHeaderLabels([self.prefs.text(key) for key in ("excel_position","excel_source_header","excel_analysis_name","excel_sample_type","excel_target_type")])
        self.range_toggle.setText(self.prefs.text("excel_range_options"));self.render_range()
        self.mapping_toggle.setText(self.prefs.text("excel_columns"))
        if self.metadata:self.note.setText(self.prefs.text("excel_pending",name=__import__("pathlib").Path(self.metadata["source_path"]).name))
        if self.last_preview:
            self.render_summary(self.last_preview)
            for row,column in enumerate(self.last_preview["columns"]):
                self.mapping.item(row,3).setText(", ".join(self.prefs.text("type."+kind) for kind in column["observed_types"]))
        elif getattr(self,"last_error_code",None):
            self.summary.setText(self.prefs.text("error."+self.last_error_code))
        for widget in self.controls.values():
            if widget.minimum()==0:widget.setSpecialValueText(self.prefs.text("automatic"))
        del block_mapping
        for choice in self.type_combos.values():
            block=QSignalBlocker(choice)
            for index,kind in enumerate(TYPES):choice.setItemText(index,self.prefs.text("type."+kind))
            del block
