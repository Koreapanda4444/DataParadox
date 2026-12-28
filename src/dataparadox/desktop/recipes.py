"""Ordered, reversible preparation. No user code, imputation or row deduplication."""
from pathlib import Path
import os
import polars as pl
from dataparadox.data import load_dataset,ParseOptions,ROW_ID
from dataparadox.identity import fingerprint
from dataparadox.population import apply_filters
from .preparation_protocol import PreparationPayload
from .preparation import PreparationError
from .workbook_preview import coerce_value,display_value
from .prepared_inputs import private_stage,publish_input
from .projects import ProjectStore

RECIPE_VERSION='dataparadox-prep:1'
DTYPES={'string':pl.String,'integer':pl.Int64,'float':pl.Float64,'boolean':pl.Boolean,'date':pl.Date}


def transform(frame,recipe,*,cancelled=None,progress=None):
    """Return full-scope accounting. Abort conversions can be previewed, never applied."""
    counts=[];allowed=True
    def check():
        if cancelled and cancelled():raise PreparationError('preparation_cancelled')
    for index,step in enumerate(recipe):
        check();before=(frame.height,frame.width);failures=changed=0
        if step.enabled:
            if step.operation!='filter' and (not step.columns or len(set(step.columns))!=len(step.columns) or set(step.columns)-set(frame.columns) or ROW_ID in step.columns):raise PreparationError('recipe_invalid')
            if step.operation=='drop':
                if len(step.columns)==frame.width:raise PreparationError('recipe_invalid')
                frame=frame.drop(step.columns)
            elif step.operation=='filter':
                if step.condition is None:raise PreparationError('recipe_invalid')
                frame=apply_filters(frame,[step.condition])
            else:
                for column in step.columns:
                    check();series=frame[column]
                    if step.operation in ('trim','nulls'):
                        if series.dtype!=pl.String:raise PreparationError('recipe_invalid')
                        result=series.str.strip_chars() if step.operation=='trim' else series.set(series.is_in(step.values),None)
                        changed+=int((~series.eq_missing(result)).sum());frame=frame.with_columns(result)
                    elif step.operation=='cast':
                        if step.target_type not in DTYPES:raise PreparationError('recipe_invalid')
                        converted=[]
                        for row,value in enumerate(series):
                            if row%4096==0:check()
                            try:converted.append(coerce_value(value,step.target_type))
                            except PreparationError:failures+=1;converted.append(None)
                        result=pl.Series(column,converted,dtype=DTYPES[step.target_type]);changed+=len(series)-series.null_count()
                        frame=frame.with_columns(result)
                        if failures and step.errors=='abort':allowed=False
        counts.append({'index':index,'operation':step.operation,'enabled':step.enabled,'before_rows':before[0],'after_rows':frame.height,
            'before_columns':before[1],'after_columns':frame.width,'removed_rows':before[0]-frame.height,'conversion_failures':failures,'affected_values':changed,'errors':step.errors})
        if progress:progress('preparing',processed_count=index+1,total_count=len(recipe))
    check();return frame,counts,allowed


def evaluate(payload,*,cancelled=None,progress=None):
    request=PreparationPayload.model_validate(payload);source=request.source
    dataset=load_dataset(source.source_path,ParseOptions.model_validate(source.parse_options))
    if dataset.input_fingerprint!=source.input_fingerprint:raise PreparationError('input_lineage_blocked')
    original=dataset.frame.drop(ROW_ID);frame,counts,allowed=transform(original,request.recipe,cancelled=cancelled,progress=progress)
    dataset.verify_source()
    summary={'input_fingerprint':source.input_fingerprint,'recipe_version':RECIPE_VERSION,'recipe': [s.model_dump(mode='json') for s in request.recipe],
        'before_rows':original.height,'after_rows':frame.height,'before_columns':original.columns,'after_columns':frame.columns,'steps':counts,'full_validation':True,'apply_allowed':allowed}
    summary['preview_fingerprint']=fingerprint(summary)
    columns=frame.columns[:128];limit=min(100,10000//max(1,len(columns)))
    summary['columns']=columns;summary['rows']=[[display_value(v) for v in row] for row in frame.select(columns).head(limit).iter_rows()]
    summary['before_preview']={'columns':original.columns[:128],'rows':[[display_value(v) for v in row] for row in original.select(original.columns[:128]).head(min(100,10000//max(1,min(original.width,128)))).iter_rows()]}
    return request,frame,summary


def prepare(request,*,cancelled=None,progress=None):
    payload,frame,summary=evaluate(request.payload,cancelled=cancelled,progress=progress)
    if request.action=='prep_preview':return summary
    if not payload.approved or not payload.preview_fingerprint or summary['preview_fingerprint']!=payload.preview_fingerprint:raise PreparationError('input_approval_required')
    if not summary['apply_allowed']:raise PreparationError('recipe_conversion_failed')
    with ProjectStore(request.project_path,migrate=False) as project:
        version=project.input_version(payload.input_version_id)
        if not version or version['id']!=payload.expected_active_version or project.get('active_input_version_id')!=payload.expected_active_version:raise PreparationError('input_version_conflict')
        if request.project_id and request.project_id!=project.get('project_id'):raise PreparationError('input_lineage_blocked')
        active=project.source()
        if active['input_fingerprint']!=payload.source.input_fingerprint or Path(active['source_path']).resolve()!=Path(payload.source.source_path).resolve():raise PreparationError('input_lineage_blocked')
        with private_stage(project,request.job_id) as (stage,owner):
            candidate=stage/'candidate.parquet'
            with candidate.open('xb') as stream:frame.write_parquet(stream);stream.flush();os.fsync(stream.fileno())
            from .inputs import inspect_input
            metadata=inspect_input(candidate);metadata['preparation_counts']={key:summary[key] for key in ('before_rows','after_rows','steps','full_validation')}
            return publish_input(project,request.job_id,candidate,metadata,origin_path=payload.source.source_path,origin_fingerprint=payload.source.input_fingerprint,
                original_options={'format':'recipe','parent_input_version':version['id'],'preview_fingerprint':summary['preview_fingerprint'],'counts':metadata['preparation_counts']},
                parser_version=RECIPE_VERSION,expected_active_version=payload.expected_active_version,parent_id=version['id'],recipe=summary['recipe'],cancelled=cancelled,progress=progress)
