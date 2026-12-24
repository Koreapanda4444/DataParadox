"""Local conclusion audit: baseline gate, authorized search, exact witnesses."""

from fractions import Fraction
from importlib.metadata import version, PackageNotFoundError
import platform
import time
from uuid import uuid4

import polars as pl
from . import ARTIFACT_VERSION, __version__
from .aggregate import aggregate, comparison, metric_population, baseline_claim_status, numerically_indeterminate
from .contracts import MetricSpec, ClaimSpec, ScanPolicy, ClaimRegistration
from .data import DatasetHandle, load_dataset, ROW_ID
from .detectors import evaluate_d01, analysis_anchor, d01_evidence, d02_evidence, d03_evidence
from .eligibility import metric_gate
from .identity import claim_fingerprint, fingerprint
from .manifest import SearchLedger
from .numeric import NumericError, exact
from .planner import Planner
from .population import baseline_frame, compare_frames, reference_frame, exclude_whole_category


def execution_environment():
    packages={}
    for package in ('polars','pydantic','scipy','jsonschema'):
        try: packages[package]=version(package)
        except PackageNotFoundError: packages[package]='unavailable'
    return {'python':platform.python_version(),'platform':platform.platform(),'dependencies':packages}


def _effect_output(frame, metric, executor=None):
    a,b,delta=comparison(executor.summarize(frame,metric) if executor else aggregate(frame.frame,metric),metric.comparison_levels)
    return a,b,delta


def _witness(candidate, claim, delta, a, b, reference_delta, cost, category, *, population_change=False):
    threshold=Fraction(claim.minimum_effect)
    oriented=delta if claim.relation=='A_gt_B' else -delta
    if oriented>=-threshold: return None
    target={'excluded_stratum_key':category} if population_change else {'stratum_key':category}
    identifier=fingerprint({'version':'1.7','candidate':candidate['candidate_id'],'target':target})
    return {'witness_id':identifier,'candidate_id':candidate['candidate_id'],**target,
            'flip_type':'population_change_contrast' if population_change else 'conditional_contrast',
            'witness_status':'flip_observed','reference_effect_delta':float(reference_delta),
            'reference_effect_exact':exact(reference_delta),'contrasted_effect_delta':float(delta),
            'contrasted_effect_exact':exact(delta),'support_A':int(a.denominator),'support_B':int(b.denominator),
            'witness_cost':cost,'evidence_ids':[], 'validation_status':'not_validated','causal_status':'not_established'}


def _evaluate_candidate(dataset, registered, metric, claim, policy, candidate, baseline_delta, executor=None):
    split=candidate['split_columns'][0]
    reference,missing=reference_frame(dataset,registered,split,claim.missing_split_policy,metric.comparison_column)
    if reference is None: raise NumericError('missing_split_deferred_after_gate')
    ra,rb,rd=_effect_output(reference,metric,executor)
    comparability=compare_frames(registered,reference)
    removed_rows=registered.frame.filter(pl.col(split).is_null())
    if removed_rows.height:
        removed_totals=aggregate(removed_rows,metric)
        missing['excluded_support_by_group_exact']={g:exact(v.denominator) for (_,g),v in removed_totals.items()}
        missing['excluded_numerator_by_group_exact']={g:exact(v.numerator) for (_,g),v in removed_totals.items()}
    reference_status=baseline_claim_status(rd,claim,numerically_indeterminate=numerically_indeterminate(rd,metric,claim.minimum_effect,max(abs(ra.value),abs(rb.value))))
    valid=comparability=='same' and reference_status=='baseline_supported_descriptively' and metric.kind!='count_rate'
    if metric.kind=='count_rate':candidate['reason_codes'].append('blocked_missing_exposure_witness_cost_contract')
    transformed=reference
    population_change=candidate['transform_family']=='exclude_whole_stratum'
    items=[]
    if population_change:
        category=candidate['transform_parameters']['excluded_stratum_key']
        transformed=exclude_whole_category(dataset,reference,split,category)
        a,b,delta=_effect_output(transformed,metric,executor)
        baseline_a,baseline_b,_=_effect_output(registered,metric,executor)
        removed=(baseline_a.denominator+baseline_b.denominator)-(a.denominator+b.denominator)
        cost={'unit':'excluded_support_fraction','value':float(removed/(baseline_a.denominator+baseline_b.denominator)),
              'value_exact':exact(removed/(baseline_a.denominator+baseline_b.denominator)),
              'excluded_support_exact':exact(removed),'baseline_support_exact':exact(baseline_a.denominator+baseline_b.denominator)}
        result={'math_reversal_status':'not_applicable_population_change','baseline_effect':float(rd),
                'baseline_effect_exact':exact(rd),'contrasted_effect':float(delta),'contrasted_effect_exact':exact(delta),
                'contrasted_metrics':{'A':a.output(),'B':b.output()},'population_changed':True,
                'comparison_scope_changed':False,'estimand_changed':'unknown','causal_status':'not_established'}
        contrasts=[{'category':category,'delta':delta,'a':a,'b':b,'cost':cost}]
    else:
        result=evaluate_d01(reference,metric,split,policy,executor)
        by_split=executor.summarize(reference,metric,split) if executor else aggregate(reference.frame,metric,split)
        contrasts=[]
        for row in result['subgroup_effects']:
            a,b,delta=comparison(by_split,metric.comparison_levels,row['stratum_key'])
            contrasts.append({'category':row['stratum_key'],'delta':delta,'a':a,'b':b,
                              'cost':{'unit':'additional_split_column_count','value':1,'value_exact':{'numerator':1,'denominator':1}}})
    candidate.update(registered_baseline_population_fingerprint=registered.population_fingerprint,
                     candidate_reference_population_fingerprint=reference.population_fingerprint,
                     transformed_population_fingerprint=transformed.population_fingerprint,
                     registered_baseline_claim_status='baseline_supported_descriptively',candidate_reference_claim_status=reference_status,
                     baseline_frame_comparability=comparability,claim_comparison_valid=valid,
                     registered_to_reference_changed=comparability!='same',
                     reference_to_transformed_changed=compare_frames(reference,transformed)!='same',
                     population_change_steps=transformed.population_change_steps,missingness_accounting=missing,
                     resolution_status='resolved',resolved_analysis_fingerprint=fingerprint({
                         'registered':registered.population_fingerprint,'reference':reference.population_fingerprint,
                         'transformed':transformed.population_fingerprint,'metric':metric,'support_A':ra.output(),'support_B':rb.output()}),
                     math_reversal_status=result['math_reversal_status'],result=result)
    if not valid:
        candidate['frame_change_contrast']={'status':'blocked_unapproved_frame_change' if comparability=='changed' else 'blocked_frame_comparability',
                                           'registered_effect':float(baseline_delta),'candidate_reference_effect':float(rd)}
    anchor=analysis_anchor(dataset.input_fingerprint,metric,registered,transformed,split)
    candidate['phenomenon_id']=anchor
    evidence=[]
    if not population_change:
        e=d01_evidence(candidate['candidate_id'],anchor,result)
        if e: evidence.append(e)
        heterogeneity=d02_evidence(candidate['candidate_id'],anchor,result)
        if heterogeneity:evidence.append(heterogeneity)
        denominator=d03_evidence(candidate['candidate_id'],anchor,result,policy.standardization_reference_weights)
        if denominator:evidence.append(denominator)
        if metric.kind=='arithmetic_mean':
            from .influence import influence_diagnostic,d04_evidence
            result['influence']=influence_diagnostic(reference.frame,metric)
            influence=d04_evidence(candidate['candidate_id'],anchor,result['influence'])
            if influence:evidence.append(influence)
    numeric_uncertain=[c for c in contrasts if numerically_indeterminate(c['delta'],metric,claim.minimum_effect,max(abs(c['a'].value),abs(c['b'].value)))]
    if numeric_uncertain:
        candidate['claim_comparison_valid']=False
        candidate['reason_codes'].append('numerically_indeterminate_claim_contrast')
    if valid:
        for contrast in contrasts:
            if contrast in numeric_uncertain:continue
            w=_witness(candidate,claim,contrast['delta'],contrast['a'],contrast['b'],rd,contrast['cost'],contrast['category'],population_change=population_change)
            if w: items.append(w)
    if population_change and delta*baseline_delta<0:
        evidence.append({'evidence_id':fingerprint({'anchor':anchor,'candidate':candidate['candidate_id'],'detector':'D07','version':'1.7'}),
                         'phenomenon_id':anchor,'candidate_id':candidate['candidate_id'],'detector_id':'D07',
                         'subtype':'scenario_sign_instability','witness_ids':[],'validation_status':'not_validated','causal_status':'not_established',
                         'reference_effect_exact':exact(baseline_delta),'contrasted_effect_exact':exact(delta)})
    if population_change and items:
        evidence.append({'evidence_id':fingerprint({'anchor':anchor,'candidate':candidate['candidate_id'],'detector':'CLAIM','version':'1.7'}),
                         'phenomenon_id':anchor,'candidate_id':candidate['candidate_id'],'detector_id':'CLAIM',
                         'subtype':'population_change_contrast','witness_ids':[],'result':result})
    for e in evidence:e['witness_ids']=[w['witness_id'] for w in items]
    for w in items:w['evidence_ids']=[e['evidence_id'] for e in evidence]
    candidate.update(evidence_ids=[e['evidence_id'] for e in evidence],witness_ids=[w['witness_id'] for w in items],claim_flip_observed=bool(items))
    # Exact, valid nonflipping contrasts feed C14 without recomputing the candidate.
    candidate['evaluated_contrasts']=[{'stratum_key':c['category'],'effect_exact':exact(c['delta']),
                                       'support_A':int(c['a'].denominator),'support_B':int(c['b'].denominator),'witness_cost':c['cost']}
                                      for c in contrasts if c not in numeric_uncertain] if valid else []
    return evidence,items


def _findings(evidence,candidates,run_id):
    by_anchor={}
    records={c['candidate_id']:c for c in candidates}
    for e in evidence:
        p=e['phenomenon_id']
        f=by_anchor.setdefault(p,{'finding_id':fingerprint({'run':run_id,'anchor':p}),'phenomenon_id':p,
                                 'candidate_ids':[],'finding_class':('heterogeneity' if e['detector_id']=='D02' else 'sensitive_conclusion' if e['detector_id'] in ('D03','D04','D07') else 'observed_reversal'),'subtype':e['subtype'],
                                 'math_reversal_status':records[e['candidate_id']]['math_reversal_status'],
                                 'claim_flip_observed':False,'observation_status':'observed_exact','validation_status':'not_validated',
                                 'inference_scope':'descriptive_only','causal_status':'not_established',
                                 'evidence_ids':[],'witness_ids':[],'related_phenomenon_ids':[]})
        if e['candidate_id'] not in f['candidate_ids']:f['candidate_ids'].append(e['candidate_id'])
        f['evidence_ids'].append(e['evidence_id'])
        f['witness_ids']=sorted(set(f['witness_ids']+e['witness_ids']))
        f['claim_flip_observed']=bool(f['witness_ids'])
        r=records[e['candidate_id']]['result']
        for key in ('baseline_effect','baseline_effect_exact','contribution','population_changed','estimand_changed','comparison_scope_changed'):
            if key in r:f[key]=r[key]
    found=list(by_anchor.values())
    for f in found:
        f['related_phenomenon_ids']=[{'phenomenon_id':g['phenomenon_id'],'reason':'population_variant'} for g in found
                                    if g is not f and any(records[c]['split_columns']==records[d]['split_columns'] for c in f['candidate_ids'] for d in g['candidate_ids'])]
    return found


def audit(data, metric, claim, policy=None, *, registration=None, cancelled=None, _scan_descriptive=False, progress=None):
    def notify(phase,**values):
        if progress:progress(phase,**values)
    notify('loading')
    dataset=data if isinstance(data,DatasetHandle) else load_dataset(data)
    metric=metric if isinstance(metric,MetricSpec) else MetricSpec.model_validate(metric)
    claim=claim if isinstance(claim,ClaimSpec) else ClaimSpec.model_validate(claim)
    claim.check_metric(metric)
    policy=policy or ScanPolicy(max_candidates_executed=None if claim.search_profile=='exhaustive_small' else 1000)
    dataset.verify_source()
    from .executor import AggregateExecutor
    executor=AggregateExecutor(policy.cache_max_bytes,cancelled)
    registered=baseline_frame(dataset,claim.baseline_population_filters)
    gate=metric_gate(dataset,metric)
    reason_codes=gate.reason_codes.copy()
    baseline_metrics=None
    status='not_computable'
    missing={}
    memory_blocked=policy.memory_budget_bytes is not None and dataset.frame.estimated_size()>policy.memory_budget_bytes
    if memory_blocked:reason_codes.append('estimated_dataframe_memory_budget_exceeded')
    if gate.status=='eligible' and not memory_blocked:
        try:
            registered,missing=metric_population(dataset,registered,metric)
            ba,bb,bd=_effect_output(registered,metric,executor)
            baseline_metrics={'A':ba.output(),'B':bb.output(),'effect_delta':float(bd),'effect_exact':exact(bd)}
            status=baseline_claim_status(bd,claim,numerically_indeterminate=numerically_indeterminate(bd,metric,claim.minimum_effect,max(abs(ba.value),abs(bb.value))))
        except NumericError as exc:
            reason_codes.append(str(exc))
    notify('baseline')
    planner=Planner(dataset,registered,metric,claim,policy)
    ledger=SearchLedger();evidence=[];witnesses=[]
    start=time.monotonic()
    should_search=status=='baseline_supported_descriptively' or (_scan_descriptive and baseline_metrics is not None)
    if should_search:
        notify('planning')
        iterator=planner.candidates()
        while policy.max_candidates_generated is None or len(ledger.records)<policy.max_candidates_generated:
            try:candidate=next(iterator)
            except StopIteration:break
            key=candidate['candidate_id'];ledger.add(candidate)
            if candidate['gate_status']!='eligible':continue
            timed_out=policy.time_budget_seconds is not None and time.monotonic()-start>=policy.time_budget_seconds
            stopped=bool(cancelled and cancelled())
            if timed_out or stopped:
                candidate['reason_codes'].append('time_budget_exhausted' if timed_out else 'cancelled')
                break
            if policy.max_candidates_executed is not None and ledger.evaluation_attempt_total>=policy.max_candidates_executed:
                continue
            ledger.transition(key,'scheduled');ledger.transition(key,'attempted')
            try:
                ev,ws=_evaluate_candidate(dataset,registered,metric,claim,policy,candidate,bd,executor)
                evidence.extend(ev);witnesses.extend(ws)
                ledger.transition(key,'finding' if ev else 'no_finding')
                notify('evaluating',processed_count=ledger.evaluation_attempt_total)
            except (NumericError,ValueError,pl.exceptions.PolarsError) as exc:
                candidate['reason_codes'].append(str(exc))
                ledger.transition(key,'execution_error')
    candidates=ledger.finalize()
    run_id=str(uuid4())
    findings=_findings(evidence,candidates,run_id)
    manifest=ledger.snapshot(enumeration_complete=planner.enumeration_complete,universe_defined=should_search,
                             findings=findings,evidence=evidence,witnesses=witnesses,duplicate_suppressed_count=planner.duplicate_suppressed_count)
    notify('validating',processed_count=manifest['execution_attempted_count'],total_count=manifest['eligible_count'] if manifest['enumeration_complete'] else None)
    semantic_fp=claim_fingerprint(claim,metric)
    registration=registration or ClaimRegistration(claim_fingerprint=semantic_fp)
    if registration.claim_fingerprint!=semantic_fp:raise ValueError('registration_claim_mismatch')
    environment=execution_environment()
    resolved={'metric_spec':metric.model_dump(),'claim_spec':claim.model_dump(),'policy':policy.model_dump(),
              'parse_options':dataset.parse_options.model_dump(),'numeric_policy':'exact_integer_binomial_and_decimal_threshold_1.7'}
    artifact={'artifact_schema_version':ARTIFACT_VERSION,'export_profile':'local_full',
              'run':{'run_id':run_id,'engine_version':__version__,'input_fingerprint':dataset.input_fingerprint,
                     'schema_fingerprint':dataset.schema_fingerprint,'config_fingerprint':fingerprint(resolved),
                     'claim_fingerprint':semantic_fp,**registration.model_dump(),'id_canonicalization_version':'1.7',
                     'candidate_canonicalization_version':'1.7','holdout_usage_ledger_status':'not_used',
                     'execution_environment':environment,'random_seed':policy.random_seed},
              'metric_spec':metric.model_dump(),'claim_spec':claim.model_dump(),'claim_status':status,
              'baseline_metrics':baseline_metrics,'registered_baseline_population_fingerprint':registered.population_fingerprint,
              'missingness_accounting':missing,'eligibility':gate.model_dump(),'reason_codes':reason_codes,
              'candidate_universe_definition':planner.definition,'manifest':manifest,
              'candidate_index':{'storage':'embedded','schema_version':'1.7','count':len(candidates),'uri':None,'sha256':None},
              'candidates':candidates,'findings':findings,'evidence':evidence,'witnesses':witnesses,
              'claim_flip_summary':{'claim_flip_search_status':manifest['claim_flip_search_status'],
                                    'witness_item_count':len(witnesses),'minimality_status_by_family':{}},
              'flip_frontier':{'status':'not_evaluated','frontier_completeness':'not_evaluated','items':[]},
              'near_miss':{'status':'not_evaluated','items':[]},'resolved_config':resolved,
              'reproduction':{'status':'recipe_available','bundle_schema_version':'1.7','included_raw_data':False,
                              'reproduction_status':'not_run','input_required_for_full_replay':True}}
    from .alternatives import derive_alternatives,derive_pareto_frontier
    derive_alternatives(artifact,policy.top_k_per_family)
    derive_pareto_frontier(artifact)
    from .robustness import derive_robustness
    artifact['robustness_envelope']=derive_robustness(artifact)
    artifact['multiple_testing_context']={'detector_id':'D08','status':'descriptive_no_pvalues','family_defined':False,
                                          'tested_candidate_count':manifest['executed_count'],
                                          'selection_warning':'Exploratory search is not independent confirmation.'}
    from .interpretation import interpretation_risks
    artifact['resource_usage']={'aggregate_cache':executor.statistics(),'dataframe_estimated_bytes':dataset.frame.estimated_size(),
                                'memory_budget_bytes':policy.memory_budget_bytes,'memory_limit_scope':'estimated_dataframe_soft_gate_not_process_rss'}
    artifact['interpretation_risks']=interpretation_risks(metric)
    artifact['analysis_correspondence']={'metric_definition_key':fingerprint(metric),'claim_semantic_key':semantic_fp,
                                        'audit_diff_status':'not_implemented_followup','advanced_redundancy_status':'not_implemented_followup'}
    for record in candidates:
        record['analysis_correspondence_key']=fingerprint({'metric':metric,'split':record['split_columns'],
                                                          'family':record['transform_family'],'parameters':record['transform_parameters']})
    from .validation import comparison_uncertainty
    if baseline_metrics is not None:
        try:artifact['baseline_uncertainty']=comparison_uncertainty(registered.frame,metric)
        except ValueError as exc:artifact['baseline_uncertainty']={'validation_status':'not_validated','reason_code':str(exc)}
    dataset.verify_source()
    return artifact
