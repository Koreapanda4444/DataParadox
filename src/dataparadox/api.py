"""Public Python API and the explicitly exploratory ScanArtifact profile."""

import copy
import json
from pathlib import Path
from uuid import uuid4

from jsonschema import Draft202012Validator
from pydantic import Field
from .contracts import Contract,MetricSpec,ClaimSpec,ScanPolicy
from .data import load_dataset,profile_dataset,ROW_ID,DatasetHandle
from .aggregate import metric_population,aggregate,comparison
from .population import baseline_frame
from .configuration import atomic_write
from .engine import audit as audit_engine,execution_environment
from .identity import fingerprint


class ScanConfig(Contract):
    metrics:list[MetricSpec]=Field(default_factory=list)
    split_columns:list[str]|None=None
    policy:ScanPolicy=Field(default_factory=ScanPolicy)
    max_metrics:int=Field(default=8,ge=1)
    auto_safe:bool=True


class AnalysisResult(Contract):
    artifact:dict

    def __getitem__(self,key):return self.artifact[key]

    def export_json(self,path):
        if self.artifact.get('artifact_profile')=='scan':validate_scan_artifact(self.artifact)
        else:
            from .artifact import validate_artifact
            validate_artifact(self.artifact)
        atomic_write(path,json.dumps(self.artifact,ensure_ascii=False,indent=2,allow_nan=False)+'\n')

    def export_html(self,path):
        if self.artifact.get('artifact_profile')!='scan':
            from .report import export_artifact
            return export_artifact(self.artifact,path)
        from html import escape
        rows=''.join('<tr><td>'+escape(a['metric_spec']['metric_id'])+'</td><td>'+str(len(a['findings']))+'</td><td>'+escape(a['manifest']['search_status'])+'</td></tr>' for a in self.artifact['analyses'])
        atomic_write(path,'<!doctype html><html lang="en"><meta charset="utf-8"><title>DataParadox exploratory scan</title><h1>Exploratory scan</h1><p>PRIVATE LOCAL OUTPUT. Claims were not preregistered. Raw rows and subgroup cells are omitted.</p><table><thead><tr><th>Metric</th><th>Findings</th><th>Search</th></tr></thead><tbody>'+rows+'</tbody></table></html>')


def _auto_safe_metrics(dataset,config):
    frame=dataset.frame;metrics=[]
    binary=[c for c in frame.columns if c!=ROW_ID and set(str(v) for v in frame[c].drop_nulls().unique().to_list())=={'0','1'}]
    comparisons=[c for c in frame.columns if c!=ROW_ID and frame[c].drop_nulls().n_unique()==2]
    for target in binary:
        for group in comparisons:
            if group==target:continue
            metrics.append(MetricSpec(metric_id='value_1_proportion_'+target+'_by_'+group,grain='individual',kind='binomial_rate',
                                      target=target,positive_label='1',negative_label='0',comparison_column=group,
                                      comparison_levels=sorted(str(v) for v in frame[group].drop_nulls().unique().to_list()),unit='proportion'))
            if len(metrics)>=config.max_metrics:return metrics
    return metrics


def scan(data,config=None,*,cancelled=None,progress=None):
    config=config if isinstance(config,ScanConfig) else ScanConfig.model_validate(config or {})
    dataset=data if isinstance(data,DatasetHandle) else load_dataset(data)
    metrics=config.metrics[:config.max_metrics] or (_auto_safe_metrics(dataset,config) if config.auto_safe else [])
    analyses=[];remaining=config.policy.max_candidates_executed
    for metric in metrics:
        if cancelled and cancelled():raise ValueError('scan_cancelled')
        splits=config.split_columns if config.split_columns is not None else [c for c in dataset.frame.columns
            if c not in (ROW_ID,metric.comparison_column,metric.target,metric.numerator,metric.denominator,metric.value_column)
            and 2<=dataset.frame[c].drop_nulls().n_unique()<=config.policy.max_categories_per_split]
        relation='A_gt_B'
        try:
            registered,_=metric_population(dataset,baseline_frame(dataset,[]),metric)
            _,_,delta=comparison(aggregate(registered.frame,metric),metric.comparison_levels)
            if delta<0:relation='A_lt_B'
        except ValueError:pass
        internal=ClaimSpec(claim_id='internal_exploratory_reference',metric_id=metric.metric_id,comparison_levels=metric.comparison_levels,
                           relation=relation,allowed_transformations=['stratify'],allowed_split_columns=splits,search_profile='auto_default')
        policy=config.policy.model_copy(update={'max_candidates_executed':remaining})
        run=audit_engine(dataset,metric,internal,policy,_scan_descriptive=True,cancelled=cancelled,progress=progress)
        if cancelled and cancelled():raise ValueError('scan_cancelled')
        if remaining is not None:remaining=max(0,remaining-run['manifest']['execution_attempted_count'])
        findings=[{k:v for k,v in f.items() if k not in ('finding_id','claim_flip_observed','witness_ids')} for f in run['findings']]
        evidence=[{k:v for k,v in e.items() if k!='witness_ids'} for e in run['evidence']]
        candidates=[{k:v for k,v in c.items() if k not in ('claim_flip_observed','witness_ids','registered_baseline_claim_status','candidate_reference_claim_status','evaluated_contrasts')} for c in run['candidates']]
        manifest=run['manifest']|{'witness_item_count':0,'claim_flip_search_status':'not_applicable_scan'}
        analyses.append({'metric_spec':metric.model_dump(),'baseline_metrics':run['baseline_metrics'],'manifest':manifest,
                         'candidates':candidates,'findings':findings,'evidence':evidence,'robustness_envelope':run['robustness_envelope'],
                         'eligibility':run['eligibility'],'reason_codes':run['reason_codes']})
    result={'artifact_schema_version':'1.7','artifact_profile':'scan','export_profile':'local_full',
            'run':{'run_id':str(uuid4()),'engine_version':__import__('dataparadox').__version__,'execution_environment':execution_environment()},
            'input_fingerprint':dataset.input_fingerprint,'scan_config':config.model_dump(),'profile':profile_dataset(dataset),
            'analyses':analyses,'status':'completed' if analyses else 'needs_confirmation',
            'inference_scope':'descriptive_only','validation_status':'not_validated','causal_status':'not_established',
            'claim_registration_status':'not_registered_exploratory_scan',
            'interpretation_risks':__import__('dataparadox.interpretation',fromlist=['interpretation_risks']).interpretation_risks(),
            'coverage_limits':{'maximum_metric_count':config.max_metrics,'metrics_evaluated':len(analyses),'all_possible_metrics_enumerated':False},
            'warnings':['Scan patterns are exploratory and cannot be relabeled as preregistered independent confirmation.']}
    validate_scan_artifact(result);dataset.verify_source()
    return AnalysisResult(artifact=result)


def validate_scan_artifact(artifact):
    from importlib.resources import files
    schema=json.loads(files('dataparadox').joinpath('schemas/ScanArtifact.schema.json').read_text())
    Draft202012Validator(schema).validate(artifact)
    if any('claim_spec' in a or 'witnesses' in a for a in artifact['analyses']):raise ValueError('scan_must_not_export_registered_claims')
    return {'schema_status':'valid','profile':'scan'}


def reproduce_profile(artifact,data=None):
    if data is None:return {'reproduction_status':'blocked','reason_code':'original_input_required'}
    dataset=data if isinstance(data,DatasetHandle) else load_dataset(data)
    data=dataset
    if dataset.input_fingerprint!=artifact['input_fingerprint']:return {'reproduction_status':'blocked','reason_code':'input_fingerprint_mismatch'}
    profile=artifact['artifact_profile']
    if profile=='scan':
        validate_scan_artifact(artifact);rerun=scan(data,ScanConfig.model_validate(artifact['scan_config'])).artifact
        old={k:v for k,v in artifact.items() if k!='run'};new={k:v for k,v in rerun.items() if k!='run'}
    elif profile=='temporal_analysis':
        from .temporal import compare_time_windows
        old=artifact;new=compare_time_windows(data,artifact['metric_spec'],artifact['temporal_spec'])
    elif profile=='aggregation_analysis':
        from .temporal import compare_aggregation_grains
        old=artifact;new=compare_aggregation_grains(data,artifact['metric_spec'],artifact['temporal_spec'],artifact['frequencies'])
    elif profile=='missingness_analysis':
        from .diagnostics import missingness_sensitivity
        old=artifact;new=missingness_sensitivity(data,artifact['metric_spec'],artifact['missingness_spec'])
    elif profile=='small_sample_analysis':
        from .diagnostics import small_sample_diagnostics
        old=artifact;new=small_sample_diagnostics(data,artifact['metric_spec'],artifact['split_column'],warning_below=artifact['warning_below'])
    elif profile=='conditional_probability_analysis':
        from .diagnostics import conditional_probabilities
        old=artifact;new=conditional_probabilities(data,artifact['conditional_probability_spec'])
    elif profile=='trend_analysis':
        from .diagnostics import trend_correlation
        old=artifact;new=trend_correlation(data,artifact['trend_spec'])
    else:return {'reproduction_status':'blocked','reason_code':'unsupported_artifact_profile'}
    return {'reproduction_status':'matched' if old==new else 'differed','reexecuted':True}
