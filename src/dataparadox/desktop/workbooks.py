"""Bounded local XLSX reader. Source files are never edited or executed."""
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import struct
import sys
from pathlib import Path, PurePosixPath
import tempfile
import time
from zipfile import ZipFile, BadZipFile
from .preparation import PreparationError


@dataclass(frozen=True)
class WorkbookLimits:
    file_bytes: int = 128*1024*1024
    expanded_bytes: int = 256*1024*1024
    entry_bytes: int = 192*1024*1024
    shared_string_bytes: int = 32*1024*1024
    entries: int = 4096
    sheets: int = 128
    selected_cells: int = 5_000_000
    seconds: float = 60
    memory_bytes: int = 512*1024*1024


def _memory_reader():
    if sys.platform.startswith("linux"):
        import os
        page_size=os.sysconf("SC_PAGE_SIZE")
        return lambda:int(Path("/proc/self/statm").read_text().split()[1])*page_size
    if sys.platform!='win32':
        import resource
        return lambda:resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024)
    import ctypes
    from ctypes import wintypes
    class Counters(ctypes.Structure):
        _fields_=[('cb',wintypes.DWORD),('faults',wintypes.DWORD)]+[(name,ctypes.c_size_t) for name in ('peak','working','page_peak','page','nonpage_peak','nonpage','pagefile','pagefile_peak')]
    counters=Counters();counters.cb=ctypes.sizeof(counters)
    kernel=ctypes.WinDLL('kernel32',use_last_error=True);kernel.GetCurrentProcess.restype=wintypes.HANDLE
    psapi=ctypes.WinDLL('psapi',use_last_error=True);psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD]
    def read():
        if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(),ctypes.byref(counters),counters.cb):raise PreparationError('preparation_unavailable')
        return counters.working
    return read


class ReadBudget:
    def __init__(self,limits,cancelled=None,progress=None):
        self.limits=limits;self.cancelled=cancelled;self.progress=progress;self.started=time.monotonic();self.next_check=0;self.memory_reader=_memory_reader();self.observed_peak_bytes=0
    def check(self,force=False):
        now=time.monotonic()
        if not force and now<self.next_check:return
        self.next_check=now+.025
        if self.cancelled and self.cancelled():raise PreparationError('preparation_cancelled')
        self.observed_peak_bytes=max(self.observed_peak_bytes,self.memory_reader())
        if self.observed_peak_bytes>self.limits.memory_bytes:raise PreparationError('workbook_budget_exceeded')
        if now-self.started>self.limits.seconds:raise PreparationError('workbook_budget_exceeded')


def _copy_source(source,target,budget,expected=None):
    digest=hashlib.sha256();count=0
    with source.open("rb") as reader,target.open("xb") as writer:
        while chunk:=reader.read(65536):
            budget.check();count+=len(chunk)
            if count>budget.limits.file_bytes:raise PreparationError("workbook_budget_exceeded")
            writer.write(chunk);digest.update(chunk)
    fingerprint="sha256:"+digest.hexdigest()
    if expected is not None and fingerprint!=expected:raise PreparationError("workbook_source_changed")
    return fingerprint,count


def _source_matches(source,expected,budget):
    digest=hashlib.sha256();count=0
    try:
        with source.open("rb") as stream:
            while chunk:=stream.read(65536):
                budget.check();count+=len(chunk)
                if count>budget.limits.file_bytes:return False
                digest.update(chunk)
    except FileNotFoundError:return False
    return "sha256:"+digest.hexdigest()==expected


def _validate_archive(path,budget):
    # Bound central-directory allocation before ZipFile constructs ZipInfo objects.
    with path.open('rb') as stream:
        stream.seek(max(0,path.stat().st_size-65557));tail=stream.read()
    offset=tail.rfind(b'PK\x05\x06')
    if offset<0 or len(tail)-offset<22:raise PreparationError('workbook_corrupt_or_encrypted')
    _,disk,start_disk,on_disk,total,central_size,central_offset,comment=struct.unpack('<4s4H2LH',tail[offset:offset+22])
    if disk or start_disk or total==65535 or total>budget.limits.entries or on_disk!=total:
        raise PreparationError('workbook_budget_exceeded')
    if central_size>16*1024*1024 or central_offset+central_size>path.stat().st_size or len(tail)-offset!=22+comment:
        raise PreparationError('workbook_corrupt_or_encrypted')
    external=False
    with ZipFile(path) as archive:
        entries=archive.infolist();names=[entry.filename for entry in entries]
        if len(entries)>budget.limits.entries or len(set(names))!=len(names):
            raise PreparationError("workbook_budget_exceeded")
        if not {"[Content_Types].xml","xl/workbook.xml"}.issubset(names):
            raise PreparationError("workbook_corrupt_or_encrypted")
        if sum(entry.file_size for entry in entries)>budget.limits.expanded_bytes:
            raise PreparationError("workbook_budget_exceeded")
        expanded=0
        for entry in entries:
            budget.check();name=entry.filename
            if PurePosixPath(name).is_absolute() or ".." in PurePosixPath(name).parts or "\\" in name:
                raise PreparationError("workbook_corrupt_or_encrypted")
            if entry.flag_bits&1:raise PreparationError("workbook_corrupt_or_encrypted")
            if entry.file_size>budget.limits.entry_bytes:
                raise PreparationError("workbook_budget_exceeded")
            if name in ("xl/styles.xml","xl/workbook.xml") and entry.file_size>8*1024*1024:raise PreparationError("workbook_budget_exceeded")
            if name=="xl/sharedStrings.xml" and entry.file_size>budget.limits.shared_string_bytes:
                raise PreparationError("workbook_budget_exceeded")
            if name.lower().endswith("vbaproject.bin"):raise PreparationError("workbook_unsupported_format")
            if name.startswith("xl/externalLinks/") or name=="xl/connections.xml":external=True
            actual=0;tail=b"";xml=name.lower().endswith((".xml",".rels",".vml"))
            with archive.open(entry) as stream:
                while chunk:=stream.read(65536):
                    budget.check();actual+=len(chunk);expanded+=len(chunk)
                    if actual>budget.limits.entry_bytes or expanded>budget.limits.expanded_bytes:
                        raise PreparationError("workbook_budget_exceeded")
                    if xml:
                        text=tail+chunk;upper=text.upper()
                        if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
                            raise PreparationError("workbook_corrupt_or_encrypted")
                        tail=text[-32:]
        if 'xl/sharedStrings.xml' in names:
            from defusedxml.sax import make_parser
            from xml.sax.handler import ContentHandler
            class StringBudget(ContentHandler):
                count=0
                def startElement(self,name,attrs):
                    budget.check()
                    if name.split(':')[-1]=='si':
                        self.count+=1
                        if self.count>200_000:raise PreparationError('workbook_budget_exceeded')
            parser=make_parser();parser.setContentHandler(StringBudget())
            with archive.open('xl/sharedStrings.xml') as stream:parser.parse(stream)
    return external


@contextmanager
def open_bounded_workbook(source_path,expected=None,*,limits=None,cancelled=None,progress=None):
    """Parse stable scratch bytes, then verify the current source still matches."""
    limits=limits or WorkbookLimits();budget=ReadBudget(limits,cancelled,progress)
    source=Path(source_path).resolve(strict=True)
    if source.suffix.lower()!=".xlsx":raise PreparationError("workbook_unsupported_format")
    if source.stat().st_size>limits.file_bytes:raise PreparationError("workbook_budget_exceeded")
    if progress:progress("inspecting_workbook")
    with tempfile.TemporaryDirectory(prefix="dataparadox-xlsx-") as folder:
        scratch=Path(folder)/"input.xlsx";book=None
        fingerprint,size=_copy_source(source,scratch,budget,expected)
        try:
            try:
                external=_validate_archive(scratch,budget)
                from openpyxl import load_workbook
                book=load_workbook(scratch,read_only=True,data_only=False,keep_links=False)
                if len(book.worksheets)>limits.sheets:raise PreparationError("workbook_budget_exceeded")
                # Shared strings are XML-expanded before worksheet iteration.
                for sheet in book.worksheets:
                    if len(getattr(sheet,"_shared_strings",[]))>200_000:
                        raise PreparationError("workbook_budget_exceeded")
                budget.check()

            except PreparationError:raise
            except (PermissionError,FileNotFoundError):raise
            except Exception:raise PreparationError("workbook_corrupt_or_encrypted") from None
            yield book,{"source_path":str(source),"input_fingerprint":fingerprint,"file_bytes":size,
                "external_links_present":external,"external_links_updated":False,"formula_execution":False},budget
            if not _source_matches(source,fingerprint,budget):raise PreparationError("workbook_source_changed")
        finally:
            if book is not None:book.close()


def inspect_workbook(source_path,*,limits=None,cancelled=None,progress=None):
    with open_bounded_workbook(source_path,limits=limits,cancelled=cancelled,progress=progress) as (book,metadata,budget):
        from openpyxl import __version__
        metadata.update(parser="openpyxl",parser_version=__version__,read_only=True,
            sheets=[{"name":sheet.title,"state":sheet.sheet_state,
                "declared_rows":sheet.max_row,"declared_columns":sheet.max_column,
                "dimensions_are_hints":True} for sheet in book.worksheets])
        metadata["suggested_sheet"]=next((sheet.title for sheet in book.worksheets if sheet.sheet_state=="visible"),None)
    return metadata


def ensure_no_formulas(selection,*,limits=None,cancelled=None,progress=None):
    from .preparation_protocol import WorkbookSelection
    selection=WorkbookSelection.model_validate(selection)
    with open_bounded_workbook(selection.source_path,selection.input_fingerprint,limits=limits,cancelled=cancelled,progress=progress) as (book,metadata,budget):
        if selection.sheet not in book.sheetnames:raise PreparationError("workbook_sheet_not_found")
        sheet=book[selection.sheet];last_column=selection.last_column or sheet.max_column or selection.first_column
        if not 0<=last_column-selection.first_column<256:raise PreparationError("workbook_budget_exceeded")
        sheet.reset_dimensions();count=0
        for row in sheet.iter_rows(min_row=selection.header_row,max_row=selection.last_row,
                min_col=selection.first_column,max_col=last_column):
            budget.check();count+=len(row)
            if count>budget.limits.selected_cells:raise PreparationError("workbook_budget_exceeded")
            if any(getattr(cell,"data_type",None)=="f" for cell in row):
                raise PreparationError("workbook_formulas_blocked")
    return {"checked_cells":count,"formula_execution":False}
