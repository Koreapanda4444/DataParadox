"""The only Desktop-to-core adapter. No statistical formulas are implemented here."""

import copy
import json
from pathlib import Path
from dataparadox.contracts import MetricSpec,ClaimSpec
from dataparadox.data import load_dataset
from dataparadox.artifact import validate_artifact,load_candidates,ArtifactError
from dataparadox.api import scan,ScanConfig,validate_scan_artifact,reproduce_profile
from dataparadox.engine import audit
from dataparadox.manifest import validate_accounting
from .protocol import JobRequest,JobResult,AnalysisPayload,SourceReference
from .inputs import inspect_input,verify_reference,InputError
from .preview import query_page
from .projects import ProjectStore

SPECIAL_PROFILES={
 'temporal_analysis':['temporal_spec','windows','baseline_effect_exact'],
 'aggregation_analysis':['temporal_spec','summaries','frequencies'],
 'trend_analysis':['trend_spec','status'],
 'missingness_analysis':['metric_spec','missingness_spec','scenarios'],
 'small_sample_analysis':['metric_spec','split_column','cells'],
 'conditional_probability_analysis':['conditional_probability_spec','probabilities'],
 'influence_analysis':['metric_spec','diagnostic'],
 'ranking_analysis':['ranking_spec','diagnostic'],
 'testing_analysis':['testing_spec','diagnostic'],
}


def validate_result_artifact(artifact,base_dir=None):
    profile=artifact.get('artifact_profile')
    if profile is None:return validate_artifact(artifact,base_dir=base_dir)
    if profile=='scan':
        validate_scan_artifact(artifact)
        for analysis in artifact['analyses']:
            candidates={c['candidate_id']:c for c in analysis['candidates']}
            evidence={e['evidence_id']:e for e in analysis['evidence']}
            validate_accounting(analysis['manifest'],analysis['candidates'])
            if len(candidates)!=len(analysis['candidates']) or len(evidence)!=len(analysis['evidence']):raise ArtifactError('scan_duplicate_reference')
            for finding in analysis['findings']:
                if any(cid not in candidates for cid in finding['candidate_ids']) or any(eid not in evidence for eid in finding['evidence_ids']):raise ArtifactError('scan_dangling_finding')
            for item in evidence.values():
                if item['candidate_id'] not in candidates:raise ArtifactError('scan_dangling_evidence')
        return {'schema_status':'valid','profile':'scan'}
    if profile not in SPECIAL_PROFILES or artifact.get('artifact_schema_version')!='1.7':raise ArtifactError('unsupported_analysis_profile')
    if any(key not in artifact for key in SPECIAL_PROFILES[profile]) or not artifact.get('input_fingerprint'):raise ArtifactError('incomplete_specialized_artifact')
    if artifact.get('causal_status')!='not_established':raise ArtifactError('unsupported_causal_status')
    json.dumps(artifact,allow_nan=False)
    return {'schema_status':'specialized_contract_checked','profile':profile}


class DesktopService:
    def load_reference(self,reference):
        reference=reference if isinstance(reference,SourceReference) else SourceReference.model_validate(reference)
        dataset=load_dataset(reference.source_path,reference.parse_options)
        if dataset.input_fingerprint!=reference.input_fingerprint:raise InputError('source_fingerprint_changed')
        return dataset

    def analyze(self,payload,*,cancelled=None,progress=None):
        payload=payload if isinstance(payload,AnalysisPayload) else AnalysisPayload.model_validate(payload)
        dataset=self.load_reference(payload.source);metric=payload.metric;config=payload.config;mode=payload.mode
        if metric and metric.semantics_status!='confirmed':raise ValueError('metric_semantics_unconfirmed')
        if mode=='audit':
            if not metric or not payload.claim:raise ValueError('metric_and_claim_required')
            result=audit(dataset,metric,payload.claim,payload.policy,cancelled=cancelled,progress=progress)
        elif mode=='scan':
            result=scan(dataset,ScanConfig(metrics=[metric] if metric else [],split_columns=config.get('split_columns'),policy=payload.policy),cancelled=cancelled,progress=progress).artifact
        elif mode=='time_windows':
            from dataparadox.temporal import compare_time_windows
            result=compare_time_windows(dataset,metric,config)
        elif mode=='aggregation':
            from dataparadox.temporal import compare_aggregation_grains
            result=compare_aggregation_grains(dataset,metric,config['temporal_spec'],config['frequencies'])
        elif mode=='trend':
            from dataparadox.diagnostics import trend_correlation
            result=trend_correlation(dataset,config)
        elif mode=='missingness':
            from dataparadox.diagnostics import missingness_sensitivity
            result=missingness_sensitivity(dataset,metric,config)
        elif mode=='small_sample':
            from dataparadox.diagnostics import small_sample_diagnostics
            result=small_sample_diagnostics(dataset,metric,config['split_column'],warning_below=config.get('warning_below',30))
        elif mode=='conditional':
            from dataparadox.diagnostics import conditional_probabilities
            result=conditional_probabilities(dataset,config)
        elif mode=='influence':
            from dataparadox.influence import influence_diagnostic
            from dataparadox.aggregate import metric_population
            from dataparadox.population import baseline_frame
            frame,_=metric_population(dataset,baseline_frame(dataset,[]),metric)
            result={'artifact_schema_version':'1.7','artifact_profile':'influence_analysis','input_fingerprint':dataset.input_fingerprint,
                    'metric_spec':metric.model_dump(),'diagnostic':influence_diagnostic(frame.frame,metric),'causal_status':'not_established','validation_status':'not_validated'}
        elif mode=='ranking':
            from dataparadox.robustness import ranking_stability
            for values in [config['baseline'],*config['scenarios'].values()]:
                for value in values.values():
                    import math
                    if not math.isfinite(float(value)):raise ValueError('nonfinite_ranking_value')
            result={'artifact_schema_version':'1.7','artifact_profile':'ranking_analysis','input_fingerprint':dataset.input_fingerprint,
                    'ranking_spec':config,'diagnostic':ranking_stability(config['baseline'],config['scenarios'],post_hoc=config.get('post_hoc',False)),
                    'causal_status':'not_established','validation_status':'not_validated'}
        else:
            from dataparadox.validation import adjust_test_family
            result={'artifact_schema_version':'1.7','artifact_profile':'testing_analysis','input_fingerprint':dataset.input_fingerprint,
                    'testing_spec':config,'diagnostic':adjust_test_family(config['tests'],config['declared_ids'],method=config['method'],predeclared=config['predeclared']),
                    'causal_status':'not_established','validation_status':'exploratory_adjusted'}
        validate_result_artifact(result);dataset.verify_source();return result

    def reproduce_result(self,artifact,source=None,data=None):
        try:
            expected=artifact.get('input_fingerprint',artifact.get('run',{}).get('input_fingerprint'))
            if source:
                dataset=self.load_reference(source)
                if dataset.input_fingerprint!=expected:return {'reproduction_status':'blocked','reason_code':'input_fingerprint_mismatch','reexecuted':False}
                data=dataset.source_path
            elif data:
                dataset=load_dataset(data)
                if dataset.input_fingerprint!=expected:return {'reproduction_status':'blocked','reason_code':'input_fingerprint_mismatch','reexecuted':False}
            else:return {'reproduction_status':'blocked','reason_code':'original_input_required','reexecuted':False}
            profile=artifact.get('artifact_profile')
            extra={'influence_analysis':('influence','metric_spec',None),'ranking_analysis':('ranking',None,'ranking_spec'),'testing_analysis':('multiple_testing',None,'testing_spec')}
            if profile in extra:
                mode,metric_key,config_key=extra[profile]
                reference={'source_path':str(dataset.source_path),'input_fingerprint':dataset.input_fingerprint,'parse_options':dataset.parse_options.model_dump()}
                replay=self.analyze(AnalysisPayload(source=reference,mode=mode,metric=artifact[metric_key] if metric_key else None,config=artifact[config_key] if config_key else {}))
                return {'reproduction_status':'matched' if artifact==replay else 'differed','reexecuted':True,'input_fingerprint_verified':True}
            if profile:return reproduce_profile(artifact,dataset)
            from dataparadox.reproduction import reproduce
            result=reproduce(artifact,data);result.pop('detail',None);return result
        except (ValueError,OSError,KeyError):return {'reproduction_status':'blocked','reason_code':'input_or_artifact_unavailable','reexecuted':False}

    def execute(self,request,*,cancelled=None,progress=None):
        request=request if isinstance(request,JobRequest) else JobRequest.model_validate(request)
        p=request.payload;action=request.action
        if action in ('excel_inspect','excel_preview','excel_commit','quality','prep_preview','prep_commit'):
            from .preparation import execute_preparation
            payload,kind=execute_preparation(request,cancelled=cancelled,progress=progress)
        elif action=='inspect':
            options=dict(p);version_id=options.pop('input_version_id',None);project_path=options.pop('project_path',None)
            payload=inspect_input(**options);kind='input'
            if version_id:
                with ProjectStore(project_path,migrate=False) as project:
                    version=project.input_version(version_id)
                    if not version or version_id!=project.get('active_input_version_id') or not version['snapshot_relative']:raise ValueError('input_lineage_blocked')
                    if Path(payload['source_path']).resolve()!=project.internal_path(version['snapshot_relative']).resolve() or payload['input_fingerprint']!=version['input_fingerprint']:raise ValueError('input_lineage_blocked')
                    payload.update(input_version_id=version_id,origin_path=version['source_path'],origin_fingerprint=version['source_fingerprint'],copied=True)
        elif action=='preview':payload=query_page(p);kind='preview'
        elif action=='verify_source':payload=verify_reference(p['source_path'],p['input_fingerprint']);kind='verification'
        elif action=='project_create':
            with ProjectStore.create(p['path'],p['name']) as project:payload=project.metadata()|{'source':None}
            kind='project'
        elif action=='project_open':
            with ProjectStore(p['path']) as project:
                from .prepared_inputs import recover_preparations
                recovered=recover_preparations(project)
                payload=project.metadata()|{'source':project.source(),'history':project.history(),'recovered_preparations':recovered}
            kind='project'
        elif action=='analyze':payload=self.analyze(p,cancelled=cancelled,progress=progress);kind='artifact'
        elif action=='artifact_read':
            with ProjectStore(p['project_path'],migrate=False) as project:payload=project.read_artifact(p['run_id'])
            validate_result_artifact(payload);kind='artifact'
        elif action=='reproduce':
            if p.get('project_path'):
                with ProjectStore(p['project_path'],migrate=False) as project:artifact=project.read_artifact(p['run_id'])
            else:artifact=p['artifact']
            validate_result_artifact(artifact)
            payload=self.reproduce_result(artifact,p.get('source'),p.get('data'));kind='reproduction'
        elif action=='export':
            from .exports import export_result
            with ProjectStore(p['project_path'],migrate=False) as project:
                artifact=project.read_artifact(p['run_id'])
                payload=export_result(artifact,p['path'],profile=p['profile'],share_policy=p.get('share_policy'),external_index=p.get('external_index',False),protected_paths=p.get('protected_paths',[]))
                if payload.get('output_created'):project.record_export(p['run_id'],Path(p['path']).suffix,p['profile'],p['path'])
            kind='export'
        elif action=='bundle_reproduce':
            from dataparadox.bundle import reproduce_bundle
            payload=reproduce_bundle(p['bundle_path'],p.get('data'));payload.pop('detail',None)
            if payload.get('bundle_integrity_status')=='invalid':payload['reason_code']='bundle_integrity_error'
            kind='reproduction'
        elif action=='holdout':
            from dataparadox.holdout import initialize_ledger,HoldoutUsageLedger,HoldoutProtocol,register_holdout_protocol,confirm_baseline_on_holdout
            from dataparadox.configuration import load_config
            if p['operation']=='initialize':
                identifier=initialize_ledger(p['path']);payload={'ledger_id':identifier,'path':p['path'],'ledger_integrity_status':'verified_local_chain','records':[]}
            else:
                ledger=HoldoutUsageLedger(p['path'],p['expected_id']);stored,_=ledger.read()
                if p['operation']=='inspect':payload={'records':stored['records'],'ledger_integrity_status':'verified_local_chain'}
                elif p['operation'] in ('register','confirm'):
                    artifact=p['artifact'];validate_result_artifact(artifact)
                    protocol=HoldoutProtocol.model_validate(load_config(p['protocol_path']))
                    if p['operation']=='register':
                        register_holdout_protocol(ledger,protocol,artifact['run']['run_id']);payload={'ledger_integrity_status':'verified_local_chain','validation_status':'not_validated'}
                    else:payload=confirm_baseline_on_holdout(artifact,p['data'],ledger,protocol)
                    payload['records']=ledger.read()[0]['records']
                else:raise ValueError('unsupported_holdout_operation')
            if p['operation']!='initialize':payload.update(path=p['path'],ledger_id=p['expected_id'])
            if 'reason_code' in payload:
                import re
                if not re.fullmatch(r'[a-z][a-z0-9_]{0,100}',payload['reason_code']):payload['reason_code']='holdout_validation_blocked'
            kind='holdout'
        else:raise ValueError('action_not_yet_connected')
        return JobResult(job_id=request.job_id,project_id=request.project_id,run_id=request.run_id,action=action,result_type=kind,payload=payload,engine_validation='validated' if kind=='artifact' else 'not_applicable')
