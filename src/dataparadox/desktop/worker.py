"""Isolated local worker: typed JSONL events and one atomic private result file."""

import argparse
import json
import os
from pathlib import Path
import sys
import time
from dataparadox.configuration import atomic_write
from dataparadox.identity import byte_fingerprint
from .protocol import JobRequest,JobEvent,JobResult
from .services import DesktopService,validate_result_artifact


def main(argv=None):
    parser=argparse.ArgumentParser();parser.add_argument('request_file');args=parser.parse_args(argv)
    path=Path(args.request_file).resolve();root=path.parent;cancel_file=root/'cancel.flag';sequence=0;last_emit=0.;last_phase=None
    raw_request={}
    try:
        raw_request=json.loads(path.read_text(encoding='utf-8'))
        request=JobRequest.model_validate(raw_request)
    except Exception:
        from uuid import UUID
        def safe_id(key):
            try:return str(UUID(str(raw_request.get(key))))
            except Exception:return None
        code='protocol_version_mismatch' if isinstance(raw_request,dict) and raw_request.get('desktop_protocol_version',2)!=2 else 'invalid_worker_request'
        event=JobEvent(job_id=safe_id('job_id') or '00000000-0000-0000-0000-000000000000',project_id=safe_id('project_id'),run_id=safe_id('run_id'),sequence=1,event='failed',phase='done',status='failed',error_code=code)
        sys.stdout.write(event.model_dump_json()+'\n');sys.stdout.flush();return 1
    def emit(event,phase,**values):
        nonlocal sequence
        sequence+=1
        item=JobEvent(job_id=request.job_id,project_id=request.project_id,run_id=request.run_id,sequence=sequence,event=event,phase=phase,**values)
        sys.stdout.write(item.model_dump_json()+'\n');sys.stdout.flush()
    def progress(phase,**counts):
        nonlocal last_emit,last_phase
        now=time.monotonic()
        if phase==last_phase and now-last_emit<.05:return
        last_emit=now;last_phase=phase
        emit('progress',phase,**{k:v for k,v in counts.items() if k in ('processed_count','total_count','metric_index')})
    emit('started','created')
    try:
        if cancel_file.exists():emit('cancelled','cancelling',status='cancelled');return 2
        progress({'inspect':'loading','preview':'loading','analyze':'loading','reproduce':'reproducing','export':'exporting',
                  'project_open':'project','project_create':'project','excel_inspect':'inspecting_workbook','excel_preview':'inspecting_workbook','excel_commit':'preparing','quality':'quality','prep_preview':'preparing','prep_commit':'preparing'}.get(request.action,'validating'))
        result=DesktopService().execute(request,cancelled=cancel_file.exists,progress=progress)
        partial=result.result_type=='artifact' and (bool(result.payload.get('manifest',{}).get('partial_search')) or any(a.get('manifest',{}).get('partial_search') for a in result.payload.get('analyses',[])))
        if cancel_file.exists() and not partial and not result.payload.get('input_committed',False):
            emit('cancelled','cancelling',status='cancelled');return 2
        if partial:result=result.model_copy(update={'status':'partial'})
        if request.action=='analyze' and result.result_type=='artifact' and request.project_path and request.run_id:
            from .projects import ProjectStore
            with ProjectStore(request.project_path,migrate=False,check_integrity=False) as project:
                project.finish_run(request.run_id,result.status,result.payload,validate=validate_result_artifact)
        raw=(result.model_dump_json()+'\n').encode();atomic_write(root/'result.json',raw)
        emit('result','done',status=result.status,result_file='result.json',result_fingerprint=byte_fingerprint(raw));return 0
    except Exception as exc:
        if cancel_file.exists():emit('cancelled','cancelling',status='cancelled');return 2
        # Raw exception strings can contain source rows or paths and are never sent to the GUI/log.
        code='permission_denied' if isinstance(exc,PermissionError) else 'disk_full' if isinstance(exc,OSError) and exc.errno==28 else 'input_changed' if type(exc).__name__=='InputError' else 'operation_failed'
        from .preparation import PreparationError
        if isinstance(exc,PreparationError):code=exc.code
        emit('failed','done',status='failed',error_code=code);return 1


if __name__=='__main__':raise SystemExit(main())
