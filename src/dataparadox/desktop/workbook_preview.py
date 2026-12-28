"""Bounded selected-range preview and explicit, reusable scalar conversions."""
from collections import Counter
from datetime import date,datetime
import math
import re
from .preparation import PreparationError
from .preparation_protocol import WorkbookSelection
from .workbooks import open_bounded_workbook


def value_kind(value):
    if value is None:return "null"
    if isinstance(value,bool):return "boolean"
    if isinstance(value,int):return "integer"
    if isinstance(value,float):return "float"
    if isinstance(value,datetime):return "date" if value.time().isoformat()=="00:00:00" else "datetime"
    if isinstance(value,date):return "date"
    return "string"


def coerce_value(value,kind,null_values=()):
    if value is None or isinstance(value,str) and value in null_values:return None
    try:
        if kind=="string":
            return value.isoformat() if isinstance(value,(date,datetime)) else "true" if value is True else "false" if value is False else str(value)
        if kind=="integer":
            if isinstance(value,bool):raise ValueError()
            if isinstance(value,float) and (not math.isfinite(value) or not value.is_integer()):raise ValueError()
            result=int(value)
            if not -(2**63)<=result<2**63:raise ValueError()
            return result
        if kind=="float":
            if isinstance(value,bool):raise ValueError()
            result=float(value)
            if not math.isfinite(result) or isinstance(value,int) and int(result)!=value:raise ValueError()
            return result
        if kind=="boolean":
            if isinstance(value,bool):return value
            if value in (0,1) and not isinstance(value,str):return bool(value)
            if isinstance(value,str) and value.lower() in ("true","false"):return value.lower()=="true"
            raise ValueError()
        if kind=="date":
            if isinstance(value,datetime):
                if value.time().isoformat()!="00:00:00":raise ValueError()
                return value.date()
            if isinstance(value,date):return value
            text=str(value)
            if 'T' in text:
                parsed=datetime.fromisoformat(text)
                if parsed.time().isoformat()!='00:00:00':raise ValueError()
                return parsed.date()
            return date.fromisoformat(text)
    except (ValueError,TypeError,OverflowError):pass
    raise PreparationError("workbook_type_conversion_failed")


def display_value(value):
    if isinstance(value,(date,datetime)):return value.isoformat()
    if isinstance(value,float) and not math.isfinite(value):return "[non-finite value]"
    return value[:256]+"…" if isinstance(value,str) and len(value)>256 else value


def selected_headers(sheet,selection,budget):
    sheet.reset_dimensions()
    # One bounded Excel header row, independent of unreliable sheet dimensions.
    cells=next(sheet.iter_rows(min_row=selection.header_row,max_row=selection.header_row,max_col=16384),())
    end=selection.last_column or next((i+1 for i in range(len(cells)-1,-1,-1) if cells[i].value is not None),selection.first_column)
    if not 0<=end-selection.first_column<256:raise PreparationError("workbook_budget_exceeded")
    raw=[str(cells[i-1].value) if i<=len(cells) and cells[i-1].value is not None else "" for i in range(selection.first_column,end+1)]
    counts=Counter(raw);names=[];required=False
    for position,header in enumerate(raw,selection.first_column):
        explicit=selection.column_names.get(str(position))
        name=explicit if explicit is not None else header
        invalid=not name.strip() or len(name)>256 or counts[header]>1 and explicit is None
        if invalid:required=True
        names.append(name if name.strip() else "Column "+str(position))
    if len(set(names))!=len(names):required=True
    return end,raw,names,required


def merged_ranges(book,sheet,budget):
    from defusedxml.sax import make_parser
    from xml.sax.handler import ContentHandler
    found=[]
    class Merges(ContentHandler):
        def startElement(self,name,attrs):
            budget.check()
            if name.split(":")[-1]=="mergeCell":
                if len(found)>=10000:raise PreparationError("workbook_budget_exceeded")
                found.append(attrs.get("ref","")[:100])
    parser=make_parser();parser.setContentHandler(Merges())
    with book._archive.open(sheet._worksheet_path) as stream:parser.parse(stream)
    return found


def preview_workbook(payload,*,cancelled=None,progress=None):
    selection=WorkbookSelection.model_validate(payload)
    with open_bounded_workbook(selection.source_path,selection.input_fingerprint,cancelled=cancelled,progress=progress) as (book,metadata,budget):
        if selection.sheet not in book.sheetnames:raise PreparationError("workbook_sheet_not_found")
        sheet=book[selection.sheet]
        end,raw,names,mapping_required=selected_headers(sheet,selection,budget)
        width=len(names);shown=min(128,max(0,width-selection.preview_column_offset))
        if not shown:raise PreparationError("workbook_header_mapping_required")
        maximum=min(selection.preview_rows,10000//shown)
        samples=[];kinds=[Counter() for _ in names];formats=[set() for _ in names];warnings=set();formulas=errors=visited=0
        if metadata["external_links_present"]:warnings.add("external_links_not_updated")
        for cells in sheet.iter_rows(min_row=selection.first_data_row or selection.header_row+1,max_row=selection.last_row,
                min_col=selection.first_column,max_col=end):
            budget.check();visited+=1
            if visited*width>budget.limits.selected_cells:raise PreparationError("workbook_budget_exceeded")
            if visited>maximum*16:
                warnings.add("empty_row_preview_limit");break
            values=[cell.value for cell in cells]
            if selection.skip_empty_rows and all(value is None for value in values):continue
            row=[]
            for i,(cell,value) in enumerate(zip(cells,values)):
                kind=value_kind(value);kinds[i][kind]+=1
                fmt=getattr(cell,"number_format","General")
                if len(formats[i])<8:formats[i].add(fmt[:256])
                if getattr(cell,"data_type",None)=="f":formulas+=1;row.append("[formula blocked]");continue
                if getattr(cell,"data_type",None)=="e":errors+=1;row.append("[Excel error]");continue
                if isinstance(value,(int,float)) and not isinstance(value,bool) and re.match(r"^0{2,}(?:[^0]|$)",fmt):warnings.add("leading_zero_display_format")
                if kind in ("date","datetime"):warnings.add("date_format_normalized")
                row.append(display_value(value))
            samples.append(row)
            if len(samples)>=maximum:break
        columns=[];failures=[]
        for i,name in enumerate(names):
            observed=set(kinds[i])-{"null"}
            inferred=next(iter(observed)) if len(observed)==1 and next(iter(observed)) in ("integer","float","boolean","date") else "string"
            if len(observed)>1:warnings.add("mixed_column_types")
            target=selection.column_types.get(name,inferred)
            columns.append({"position":selection.first_column+i,"source_header":raw[i],"name":name,"observed_types":sorted(observed),
                "inferred_type":inferred,"selected_type":target,"formats":sorted(formats[i])})
            failed=0
            for row in samples:
                value=row[i]
                if value in ("[formula blocked]","[Excel error]"):continue
                # ISO date preview remains round-trippable; full conversion reads raw cells again.
                try:row[i]=display_value(coerce_value(value,target,selection.null_values))
                except PreparationError:failed+=1;row[i]="[conversion blocked]"
            if failed:failures.append({"column":name,"sample_failures":failed})
        if formulas:warnings.add("workbook_formulas_blocked")
        if errors:warnings.add("workbook_type_conversion_failed")
        merges=merged_ranges(book,sheet,budget)
        if merges:warnings.add("merged_cells_present")
        offset=selection.preview_column_offset
        metadata.update(selection=selection.model_dump(mode="json"),columns=columns,display_columns=names[offset:offset+shown],
            rows=[row[offset:offset+shown] for row in samples],sample_rows=len(samples),visited_rows=visited,
            shown_columns=shown,total_columns=width,full_validation=False,merged_ranges=merges,
            warnings=sorted(warnings),conversion_failures=failures,mapping_required=mapping_required,
            ready_for_approval=not mapping_required and not formulas and not errors and not failures,
            date_epoch=book.epoch.isoformat())
    return metadata
