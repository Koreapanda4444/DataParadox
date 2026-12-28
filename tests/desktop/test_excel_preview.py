from datetime import datetime
from openpyxl import Workbook
from dataparadox.desktop.workbooks import inspect_workbook
from dataparadox.desktop.workbook_preview import preview_workbook


def selection(path,**options):
    return {"source_path":str(path),"input_fingerprint":inspect_workbook(path)["input_fingerprint"],"sheet":"Sheet",**options}


def test_korean_dates_mixed_types_and_leading_zero_values_are_distinct(tmp_path):
    path=tmp_path/"types.xlsx";book=Workbook();sheet=book.active
    sheet.append(["코드","날짜","혼합","서식"]);sheet.append(["001",datetime(2026,1,2),1,1]);sheet.append(["002",datetime(2026,1,3),"text",2])
    sheet["D2"].number_format="0000";book.save(path);book.close()
    result=preview_workbook(selection(path))
    assert result["rows"][0][:2]==["001","2026-01-02"]
    assert [column["selected_type"] for column in result["columns"]]==["string","date","string","integer"]
    assert result["full_validation"] is False and result["ready_for_approval"]
    assert {"mixed_column_types","leading_zero_display_format"}<=set(result["warnings"])
    assert result["rows"][0][3]==1


def test_duplicate_and_blank_headers_require_explicit_positional_mapping(tmp_path):
    path=tmp_path/"headers.xlsx";book=Workbook();book.active.append(["x","x",None]);book.active.append([1,2,3]);book.save(path);book.close()
    payload=selection(path,last_column=3)
    result=preview_workbook(payload)
    assert result["mapping_required"] and not result["ready_for_approval"]
    fixed=preview_workbook(payload|{"column_names":{"1":"left","2":"right","3":"third"}})
    assert fixed["ready_for_approval"] and fixed["display_columns"]==["left","right","third"]


def test_preview_does_not_claim_validation_of_unsampled_formulas(tmp_path):
    path=tmp_path/"sample.xlsx";book=Workbook();book.active.append(["value"]);book.active.append([1]);book.active.append(["=1+1"]);book.save(path);book.close()
    result=preview_workbook(selection(path,preview_rows=1))
    assert result["sample_rows"]==1 and result["full_validation"] is False
    from dataparadox.desktop.workbooks import ensure_no_formulas
    from dataparadox.desktop.preparation import PreparationError
    import pytest
    with pytest.raises(PreparationError,match="formulas"):ensure_no_formulas(selection(path))


def test_gui_workbook_preview_keeps_active_input_and_live_draft(qtbot,tmp_path):
    from PySide6.QtCore import QSettings
    from dataparadox.desktop.app import MainWindow
    from dataparadox.desktop.i18n import Preferences
    path=tmp_path/"gui.xlsx";book=Workbook();book.active.append(["code","value"]);book.active.append(["001",2]);book.save(path);book.close()
    w=MainWindow(Preferences(QSettings(str(tmp_path/"ui.ini"),QSettings.Format.IniFormat)));qtbot.addWidget(w)
    w.show();assert w.create_project(tmp_path/"work.dpx","Preview")
    w.request_import(path);qtbot.waitUntil(lambda:not w.jobs.busy,timeout=20000)
    panel=w.pages["data"].excelPanel;assert panel.metadata["suggested_sheet"]=="Sheet"
    qtbot.mouseClick(panel.preview_button,__import__("PySide6.QtCore",fromlist=["Qt"]).Qt.MouseButton.LeftButton)
    qtbot.waitUntil(lambda:not w.jobs.busy,timeout=20000)
    assert panel.last_preview["rows"]==[["001",2]]
    assert w.dataset is None and w.project.source() is None
    preview=panel.last_preview;w.prefs.update(language="en")
    assert panel.last_preview is preview and panel.controls["header_row"].value()==1
    assert "Sample:" in panel.summary.text()


def test_wide_preview_is_bounded_and_can_show_later_columns(tmp_path):
    path=tmp_path/"wide.xlsx";book=Workbook();sheet=book.active
    sheet.append(["c"+str(i) for i in range(256)])
    for row in range(100):sheet.append([row]*256)
    book.save(path);book.close()
    result=preview_workbook(selection(path,preview_rows=200,preview_column_offset=128))
    assert result["display_columns"][0]=="c128"
    assert len(result["rows"])*len(result["display_columns"])<=10000
    assert len(result["columns"])==256


def test_merged_headers_and_1904_epoch_are_explicit(tmp_path):
    from openpyxl.utils.datetime import CALENDAR_MAC_1904
    path=tmp_path/"epoch.xlsx";book=Workbook();book.epoch=CALENDAR_MAC_1904;sheet=book.active
    sheet.append(["merged",None]);sheet.merge_cells("A1:B1");sheet.append([datetime(2026,1,2),"002"]);book.save(path);book.close()
    result=preview_workbook(selection(path,last_column=2))
    assert result["mapping_required"] and result["merged_ranges"]==["A1:B1"]
    assert result["date_epoch"].startswith("1904")
    assert result["rows"][0][0]=="2026-01-02"
