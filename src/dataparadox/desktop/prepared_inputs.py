"""Private, immutable input files and one atomic metadata activation."""
from contextlib import contextmanager
import hashlib,json,os,re,shutil
from pathlib import Path
from uuid import UUID,uuid4
from .projects import ProjectStore,ProjectError,utc_now
from .preparation import PreparationError


def file_fingerprint(path):
    with Path(path).open("rb") as stream:return "sha256:"+hashlib.file_digest(stream,"sha256").hexdigest()


@contextmanager
def private_stage(project,identifier):
    UUID(identifier)
    if project.data_dir.is_symlink():raise ProjectError("project_data_symlink_forbidden")
    stage=project.internal_path("staging/"+identifier);stage.parent.mkdir(parents=True,exist_ok=True);stage.mkdir()
    owner={"format":1,"project_id":project.get("project_id"),"operation_id":identifier,"pid":os.getpid()}
    try:
        with (stage/"owner.json").open("x",encoding="utf-8") as stream:json.dump(owner,stream)
        yield stage,owner
    finally:
        # This newly-created directory belongs to this operation. Preserve unknown
        # additions instead of treating another file as disposable scratch data.
        names=list(stage.iterdir()) if stage.is_dir() and not stage.is_symlink() else []
        if stage.is_dir() and not stage.is_symlink() and all(p.is_file() and not p.is_symlink() and (p.name in ("owner.json","candidate.parquet") or re.fullmatch(r"chunk-[0-9]+\.parquet",p.name)) for p in names):
            for path in names:path.unlink()
            stage.rmdir()


def publish_input(project,identifier,stage_file,metadata,*,origin_path,origin_fingerprint,
        original_options,parser_version,expected_active_version,parent_id=None,recipe=(),cancelled=None,progress=None,guard=None):
    """A collision cannot overwrite any existing file; a failed DB write stays inactive."""
    if guard:guard()
    if cancelled and cancelled():raise PreparationError("preparation_cancelled")
    identifier=str(UUID(identifier));relative="inputs/"+identifier+"/data.parquet"
    directory=project.internal_path("inputs/"+identifier);directory.parent.mkdir(parents=True,exist_ok=True);directory.mkdir()
    receipt={"format":1,"project_id":project.get("project_id"),"operation_id":identifier,"pid":os.getpid(),
        "input_fingerprint":metadata["input_fingerprint"],"snapshot_relative":relative,"published":False}
    owner_path=directory/"owner.json";created=False;committed=False
    try:
        with owner_path.open("x",encoding="utf-8") as stream:json.dump(receipt,stream)
        target=project.internal_path(relative)
        if os.name=="nt":os.rename(stage_file,target)
        else:os.link(stage_file,target,follow_symlinks=False)
        created=True;receipt["published"]=True
        from dataparadox.configuration import atomic_write
        atomic_write(owner_path,json.dumps(receipt),overwrite=True)
        if file_fingerprint(target)!=metadata["input_fingerprint"]:raise PreparationError("input_lineage_blocked")
        if cancelled and cancelled():raise PreparationError("preparation_cancelled")
        if guard:guard()
        if file_fingerprint(origin_path)!=origin_fingerprint:raise PreparationError("workbook_source_changed")
        metadata=dict(metadata,source_path=str(target),copied=True,input_version_id=identifier,
            origin_path=str(origin_path),origin_fingerprint=origin_fingerprint,input_committed=True)
        try:
            project.commit_prepared_input(identifier,metadata,source_path=str(origin_path),source_fingerprint=origin_fingerprint,
                original_options=original_options,parser_version=parser_version,expected_active_version=expected_active_version,parent_id=parent_id,recipe=recipe)
        except ProjectError as exc:
            if str(exc)=="input_version_conflict":raise PreparationError("input_version_conflict") from None
            raise
        committed=True
        return metadata
    finally:
        # A committed snapshot is never removed because IPC delivery or a late
        # cancel failed. Unknown or altered files are preserved for recovery.
        if not committed:
            target=directory/"data.parquet"
            if created and target.is_file() and not target.is_symlink() and file_fingerprint(target)==metadata["input_fingerprint"]:
                target.unlink()
            if directory.is_dir() and set(p.name for p in directory.iterdir())<= {"owner.json"}:
                if owner_path.is_file() and not owner_path.is_symlink():owner_path.unlink()
                directory.rmdir()


def commit_workbook(request,*,cancelled=None,progress=None):
    from .preparation_protocol import WorkbookCommitPayload,WorkbookSelection
    from .workbook_preview import preview_workbook,selected_headers,sheet_structure,coerce_value
    from .workbooks import open_bounded_workbook
    from .inputs import inspect_input
    import polars as pl
    commit=WorkbookCommitPayload.model_validate(request.payload)
    selection=WorkbookSelection.model_validate(commit.model_dump(exclude={"approved","preview_fingerprint","expected_active_version"}))
    preview=preview_workbook(selection.model_dump(),cancelled=cancelled,progress=progress)
    if not preview["ready_for_approval"]:raise PreparationError("workbook_header_mapping_required")
    if preview["preview_fingerprint"]!=commit.preview_fingerprint:raise PreparationError("input_approval_required")
    types={column["name"]:column["selected_type"] for column in preview["columns"]}
    dtype={"string":pl.String,"integer":pl.Int64,"float":pl.Float64,"boolean":pl.Boolean,"date":pl.Date}
    schema={name:dtype[kind] for name,kind in types.items()}
    with ProjectStore(request.project_path,migrate=False) as project:
        if request.project_id is not None and request.project_id!=project.get("project_id"):raise PreparationError("input_lineage_blocked")
        if project.get("active_input_version_id")!=commit.expected_active_version:raise PreparationError("input_version_conflict")
        with private_stage(project,request.job_id) as (stage,owner):
            with open_bounded_workbook(selection.source_path,selection.input_fingerprint,cancelled=cancelled,progress=progress) as (book,origin,budget):
                sheet=book[selection.sheet];structure=sheet_structure(book,sheet,selection,budget)
                end,raw,names,required=selected_headers(sheet,selection,budget,structure["last_value_column"])
                if required or names!=list(types):raise PreparationError("workbook_header_mapping_required")
                batch=[];batch_bytes=0;parts=[];visited=written=empty=0;max_row_bytes=1
                def flush():
                    nonlocal batch,batch_bytes
                    if not batch:return
                    path=stage/("chunk-"+str(len(parts))+".parquet")
                    with path.open("xb") as stream:pl.DataFrame(batch,schema=schema,orient="row",strict=True).write_parquet(stream)
                    parts.append(path);batch=[];batch_bytes=0;budget.check(force=True)
                if progress:progress("preparing")
                first=selection.first_data_row or selection.header_row+1;last=selection.last_row or structure["last_value_row"]
                rows=sheet.iter_rows(min_row=first,max_row=last,min_col=selection.first_column,max_col=end) if last>=first else ()
                for cells in rows:
                    budget.check();visited+=1
                    if visited*len(names)>budget.limits.selected_cells:raise PreparationError("workbook_budget_exceeded")
                    values=[cell.value for cell in cells]
                    if selection.skip_empty_rows and all(value is None for value in values):empty+=1;continue
                    if any(getattr(cell,"data_type",None)=="f" for cell in cells):raise PreparationError("workbook_formulas_blocked")
                    if any(getattr(cell,"data_type",None)=="e" for cell in cells):raise PreparationError("workbook_type_conversion_failed")
                    row=[coerce_value(value,types[name],selection.null_values) for name,value in zip(names,values)]
                    row_bytes=sum(len(value.encode("utf-8")) if isinstance(value,str) else 16 for value in row)
                    max_row_bytes=max(max_row_bytes,row_bytes);batch_bytes+=row_bytes;batch.append(row);written+=1
                    if batch_bytes>=8*1024*1024 or len(batch)>=4096:flush()
                    if progress:progress("preparing",processed_count=visited)
                flush()
                candidate=stage/"candidate.parquet"
                with candidate.open("xb") as stream:
                    if parts:pl.scan_parquet(parts).sink_parquet(stream,maintain_order=True,row_group_size=max(1,min(4096,8*1024*1024//max_row_bytes)))
                    else:pl.DataFrame(schema=schema).write_parquet(stream)
                    stream.flush();os.fsync(stream.fileno())
                budget.check(force=True)
                parser_version=__import__("openpyxl").__version__
            metadata=inspect_input(candidate);budget.check(force=True)
            metadata["preparation_counts"]={"selected_rows":visited,"output_rows":written,"empty_rows_skipped":empty,"full_validation":True}
            return publish_input(project,request.job_id,candidate,metadata,origin_path=selection.source_path,
                origin_fingerprint=selection.input_fingerprint,original_options={"format":"xlsx","selection":preview["effective_selection"],
                    "preview_fingerprint":preview["preview_fingerprint"],"counts":metadata["preparation_counts"]},
                parser_version="openpyxl:"+parser_version,expected_active_version=commit.expected_active_version,cancelled=cancelled,progress=progress,guard=lambda:budget.check(force=True))


def _process_alive(pid):
    """Unknown ownership is live. Windows kill(pid,0) is deliberately never used."""
    if not isinstance(pid,int) or pid<=0:return True
    if os.name=='nt':
        import ctypes
        from ctypes import wintypes
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD];kernel.OpenProcess.restype=wintypes.HANDLE
        handle=kernel.OpenProcess(0x1000,False,pid)
        if not handle:return ctypes.get_last_error()!=87
        try:
            code=wintypes.DWORD()
            return not kernel.GetExitCodeProcess(handle,ctypes.byref(code)) or code.value==259
        finally:kernel.CloseHandle(handle)
    try:os.kill(pid,0);return True
    except ProcessLookupError:return False
    except (OSError,OverflowError):return True


def recover_preparations(project):
    """Remove only dead, receipted scratch; preserve referenced or ambiguous files."""
    removed=0
    for kind in ('staging','inputs'):
        root=project.internal_path(kind)
        if not root.is_dir() or root.is_symlink():continue
        for directory in root.iterdir():
            if not directory.is_dir() or directory.is_symlink():continue
            try:
                UUID(directory.name);owner=directory/'owner.json'
                if owner.is_symlink() or owner.stat().st_size>4096:continue
                receipt=json.loads(owner.read_text())
                if receipt.get('format')!=1 or receipt.get('project_id')!=project.get('project_id') or receipt.get('operation_id')!=directory.name or _process_alive(receipt.get('pid')):continue
                if kind=='inputs' and project.input_version(directory.name):continue
                files=list(directory.iterdir())
                if any(not p.is_file() or p.is_symlink() for p in files):continue
                if kind=='staging':
                    if any(p.name not in ('owner.json','candidate.parquet') and not re.fullmatch(r'chunk-[0-9]+\.parquet',p.name) for p in files):continue
                else:
                    if set(p.name for p in files)-{'owner.json','data.parquet'}:continue
                    target=directory/'data.parquet'
                    if target.exists() and (receipt.get('snapshot_relative')!='inputs/'+directory.name+'/data.parquet' or file_fingerprint(target)!=receipt.get('input_fingerprint')):continue
                for path in files:path.unlink()
                directory.rmdir();removed+=1
            except (ValueError,OSError,KeyError):continue
    return removed
