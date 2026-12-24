"""Bounded immutable-byte page queries; source data is never expanded into Qt items."""

import io
from pathlib import Path
from typing import Literal
import polars as pl
from pydantic import Field
from dataparadox.contracts import Contract,FilterNode
from dataparadox.data import ParseOptions,ROW_ID
from dataparadox.identity import byte_fingerprint
from dataparadox.population import filter_expression
from .inputs import InputError

MAX_PAGE_ROWS=200
MAX_PAGE_COLUMNS=128
MAX_PAGE_CELLS=10000
MAX_CELL_CHARACTERS=256


class PreviewRequest(Contract):
    source_path:str
    input_fingerprint:str
    parse_options:ParseOptions=Field(default_factory=ParseOptions)
    offset:int=Field(default=0,ge=0)
    limit:int=Field(default=100,ge=1,le=MAX_PAGE_ROWS)
    column_offset:int=Field(default=0,ge=0)
    sort_column:str|None=None
    sort_direction:Literal['ascending','descending']='ascending'
    filters:list[FilterNode]=Field(default_factory=list)


def query_page(request):
    request=request if isinstance(request,PreviewRequest) else PreviewRequest.model_validate(request)
    source=Path(request.source_path);raw=source.read_bytes()
    if byte_fingerprint(raw)!=request.input_fingerprint:raise InputError('preview_source_changed')
    if source.suffix.lower()=='.csv':
        lazy=pl.scan_csv(io.BytesIO(raw),infer_schema=False,separator=request.parse_options.separator,
                         null_values=request.parse_options.null_values,encoding='utf8')
    elif source.suffix.lower()=='.parquet':lazy=pl.scan_parquet(io.BytesIO(raw))
    else:raise InputError('unsupported_preview_format')
    columns=lazy.collect_schema().names()
    if ROW_ID in columns:raise InputError('reserved_preview_column')
    for node in request.filters:lazy=lazy.filter(filter_expression(node,columns).fill_null(False))
    total=lazy.select(pl.len()).collect().item()
    if request.sort_column:
        if request.sort_column not in columns:raise InputError('unknown_preview_sort_column')
        lazy=lazy.sort(request.sort_column,descending=request.sort_direction=='descending',nulls_last=True)
    selected=columns[request.column_offset:request.column_offset+MAX_PAGE_COLUMNS]
    if not selected:raise InputError('preview_column_offset_out_of_range')
    limit=min(request.limit,max(1,MAX_PAGE_CELLS//len(selected)))
    page=lazy.select(selected).slice(request.offset,limit).collect()
    rows=[];clipped=0
    for values in page.iter_rows():
        row=[]
        for value in values:
            if value is None:row.append(None);continue
            text=str(value)
            if len(text)>MAX_CELL_CHARACTERS:clipped+=1;text=text[:MAX_CELL_CHARACTERS]+'…'
            row.append(text)
        rows.append(row)
    return {'columns':selected,'rows':rows,'offset':request.offset,'limit':limit,'total_rows':total,'total_columns':len(columns),
            'column_offset':request.column_offset,'truncated_display_cells':clipped,'sampled':False,'display_policy':'bounded_page_original_readonly',
            'input_fingerprint':request.input_fingerprint}
