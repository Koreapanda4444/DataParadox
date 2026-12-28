from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import pytest
from dataparadox.desktop.workbooks import inspect_workbook,ensure_no_formulas,WorkbookLimits
from dataparadox.desktop.preparation import PreparationError


def make_book(tmp_path,formula=False):
    from openpyxl import Workbook
    book=Workbook();sheet=book.active;sheet.title="한글";sheet.append(["집단","값"])
    sheet.append(["001","=1+1" if formula else 2])
    hidden=book.create_sheet("숨김");hidden.sheet_state="hidden"
    path=tmp_path/"data.xlsx";book.save(path);book.close();return path


def test_readonly_workbook_lists_hidden_sheets_without_autoselecting_them(tmp_path):
    path=make_book(tmp_path);before=path.read_bytes();metadata=inspect_workbook(path)
    assert metadata["suggested_sheet"]=="한글"
    assert metadata["sheets"][1]["state"]=="hidden"
    assert metadata["formula_execution"] is False and metadata["read_only"] is True
    assert path.read_bytes()==before
    result=ensure_no_formulas({"source_path":str(path),"input_fingerprint":metadata["input_fingerprint"],"sheet":"한글","last_column":2})
    assert result["checked_cells"]==4


def test_formulas_are_not_executed_and_selected_range_is_blocked(tmp_path):
    path=make_book(tmp_path,formula=True);metadata=inspect_workbook(path)
    selection={"source_path":str(path),"input_fingerprint":metadata["input_fingerprint"],"sheet":"한글","last_column":2}
    with pytest.raises(PreparationError,match="formulas"):ensure_no_formulas(selection)
    assert ensure_no_formulas(selection|{"last_column":1})["formula_execution"] is False


def test_workbook_limits_corruption_format_cancel_and_changed_bytes(tmp_path):
    path=make_book(tmp_path)
    with pytest.raises(PreparationError,match="budget"):inspect_workbook(path,limits=WorkbookLimits(expanded_bytes=100))
    with pytest.raises(PreparationError,match="cancelled"):inspect_workbook(path,cancelled=lambda:True)
    corrupt=tmp_path/"encrypted.xlsx";corrupt.write_bytes(bytes.fromhex("d0cf11e0a1b11ae1"))
    with pytest.raises(PreparationError,match="corrupt_or_encrypted"):inspect_workbook(corrupt)
    unsupported=tmp_path/"macro.xlsm";unsupported.write_bytes(path.read_bytes())
    with pytest.raises(PreparationError,match="unsupported_format"):inspect_workbook(unsupported)
    metadata=inspect_workbook(path);path.write_bytes(path.read_bytes()+b"changed")
    with pytest.raises(PreparationError,match="source_changed"):
        ensure_no_formulas({"source_path":str(path),"input_fingerprint":metadata["input_fingerprint"],"sheet":"한글"})


def test_external_links_are_reported_without_following_them(tmp_path,monkeypatch):
    import urllib.request
    path=make_book(tmp_path)
    with ZipFile(path,"a",ZIP_DEFLATED) as archive:
        archive.writestr("xl/externalLinks/_rels/externalLink1.xml.rels",'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/externalLinkPath" Target="https://invalid.example/private.xlsx" TargetMode="External"/></Relationships>')
    monkeypatch.setattr(urllib.request,"urlopen",lambda *a,**kw:pytest.fail("external connection followed"))
    metadata=inspect_workbook(path)
    assert metadata["external_links_present"] and metadata["external_links_updated"] is False


def test_declared_zip_item_limit_is_checked_before_allocating_zipinfo(tmp_path,monkeypatch):
    import struct
    from dataparadox.desktop import workbooks
    path=tmp_path/"too-many.xlsx"
    path.write_bytes(struct.pack("<4s4H2LH",b"PK\x05\x06",0,0,5000,5000,0,0,0))
    monkeypatch.setattr(workbooks,"ZipFile",lambda *args:pytest.fail("directory allocated before item guard"))
    with pytest.raises(PreparationError,match="budget"):inspect_workbook(path)


def test_live_memory_and_xml_entity_guards(tmp_path):
    path=make_book(tmp_path)
    with pytest.raises(PreparationError,match="budget"):inspect_workbook(path,limits=WorkbookLimits(memory_bytes=1))
    with ZipFile(path,"a",ZIP_DEFLATED) as archive:
        archive.writestr("unsafe.xml",'<!DOCTYPE x [<!ENTITY a "expand">]><x>&a;</x>')
    with pytest.raises(PreparationError,match="corrupt_or_encrypted"):inspect_workbook(path)


def test_actual_expanded_stream_is_bounded_even_if_directory_understates_size(tmp_path,monkeypatch):
    from types import SimpleNamespace
    from io import BytesIO
    from dataparadox.desktop import workbooks
    path=make_book(tmp_path)
    class Archive:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def infolist(self):
            return [SimpleNamespace(filename=name,file_size=1,flag_bits=0) for name in ("[Content_Types].xml","xl/workbook.xml")]
        def open(self,entry):return BytesIO(b"x"*2000)
    monkeypatch.setattr(workbooks,"ZipFile",lambda path:Archive())
    with pytest.raises(PreparationError,match="budget"):
        inspect_workbook(path,limits=WorkbookLimits(expanded_bytes=1000))


def test_workbook_inspection_runs_in_real_isolated_worker(qtbot,tmp_path):
    from dataparadox.desktop.jobs import JobManager
    path=make_book(tmp_path);manager=JobManager();received=[]
    manager.completed.connect(lambda request,result:received.append(result))
    manager.start("excel_inspect",{"source_path":str(path)})
    qtbot.waitUntil(lambda:not manager.busy,timeout=20000)
    assert len(received)==1 and received[0].result_type=="workbook"
    assert received[0].payload["suggested_sheet"]=="한글"


def test_linux_inherited_preexec_peak_is_not_workbook_memory(tmp_path,monkeypatch):
    import sys,resource
    if not sys.platform.startswith("linux"):pytest.skip("Linux RSS regression")
    path=make_book(tmp_path)
    original=resource.getrusage
    class Historical:
        ru_maxrss=8*1024*1024
    monkeypatch.setattr(resource,"getrusage",lambda who:Historical())
    metadata=inspect_workbook(path)
    assert metadata["read_only"]
    from dataparadox.desktop.workbooks import ReadBudget
    budget=ReadBudget(WorkbookLimits());budget.check(force=True)
    assert 0<budget.observed_peak_bytes<WorkbookLimits().memory_bytes
