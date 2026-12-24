"""Permission-safe exports through existing report, sharing and bundle APIs."""

from html import escape
import json
from pathlib import Path
from dataparadox.configuration import atomic_write
from .services import validate_result_artifact


def export_result(artifact,path,*,profile='local_full',share_policy=None,external_index=False,protected_paths=()):
    validate_result_artifact(artifact);target=Path(path).absolute()
    if target.exists() or target.is_symlink():raise ValueError('output_exists_choose_new_name')
    for protected in protected_paths:
        protected=Path(protected).absolute()
        if target==protected or protected in target.parents:raise ValueError('output_overlaps_project_or_source')
    special=artifact.get('artifact_profile')
    if profile=='share_redacted':
        if special:raise ValueError('sharing_not_supported_for_this_profile')
        from dataparadox.sharing import export_shared
        return export_shared(artifact,target,share_policy or {})
    if profile!='local_full':raise ValueError('unknown_export_profile')
    if target.suffix.lower()=='.zip':
        if special:raise ValueError('bundle_not_supported_for_this_profile_use_json_replay')
        from dataparadox.bundle import export_bundle
        result=export_bundle(artifact,target,external_index=external_index)
    elif not special:
        from dataparadox.report import export_artifact
        export_artifact(artifact,target);result={}
    else:
        raw=json.dumps(artifact,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
        suffix=target.suffix.lower()
        if suffix=='.json':content=raw
        elif suffix=='.html':
            content='<!doctype html><html lang="en"><meta charset="utf-8"><title>DataParadox '+escape(special)+'</title><main><h1>DataParadox '+escape(special)+'</h1><p>PRIVATE LOCAL OUTPUT · schema 1.7 · All values and statuses below are copied from the validated canonical result. Exploratory diagnostics do not establish causality or independent confirmation.</p><pre style="white-space:pre-wrap;overflow-wrap:anywhere">'+escape(raw)+'</pre></main></html>'
        elif suffix=='.md':
            import re
            fence='`'*max(3,1+max((len(m) for m in re.findall(r'`+',raw)),default=0))
            content='# DataParadox '+special+'\n\nPRIVATE LOCAL OUTPUT · schema 1.7 · Descriptive analysis; causality is not established.\n\n'+fence+'json\n'+raw+fence+'\n'
        else:raise ValueError('supported_output_formats_json_html_md')
        atomic_write(target,content);result={}
    return result|{'output_created':True,'profile':profile,'path':str(target),'reproduction_status':'not_run'}
