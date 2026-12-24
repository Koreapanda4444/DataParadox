"""Schema, reference, accounting, frame and exact-math validation are separate gates."""

from fractions import Fraction
from importlib.resources import files
import json
from pathlib import Path, PurePosixPath, PureWindowsPath

from jsonschema import Draft202012Validator,ValidationError as SchemaValidationError
from .alternatives import fraction, family_complete
from .contracts import MetricSpec,ClaimSpec,ScanPolicy
from .identity import claim_fingerprint,fingerprint,byte_fingerprint,candidate_identity
from .manifest import validate_accounting,claim_flip_status,ManifestError
from .numeric import sign


class ArtifactError(ValueError):
    pass


def _require(condition,reason):
    if not condition:raise ArtifactError(reason)


def _unique(items,key):
    result={r[key]:r for r in items}
    _require(len(result)==len(items),'duplicate_'+key)
    return result


def safe_relative_path(root, uri):
    _require(isinstance(uri,str) and uri and '\\' not in uri,'invalid_relative_index_path')
    path=PurePosixPath(uri)
    _require(path.as_posix()==uri,'noncanonical_relative_index_path')
    _require(not path.is_absolute() and not PureWindowsPath(uri).drive and all(p not in ('.','..','') for p in path.parts)
             and '://' not in uri,'index_path_escape')
    root=Path(root).resolve(strict=True)
    current=root
    for part in path.parts:
        current=current/part
        _require(not current.is_symlink(),'index_symlink_forbidden')
    _require(current.resolve().is_relative_to(root),'index_path_escape')
    return current


def load_candidates(artifact,base_dir=None):
    index=artifact['candidate_index']
    if index['storage']=='embedded':return artifact['candidates']
    _require(base_dir is not None,'external_candidate_index_requires_bundle_root')
    path=safe_relative_path(base_dir,index['uri'])
    _require(path.is_file(),'missing_external_candidate_index')
    raw=path.read_bytes()
    _require(byte_fingerprint(raw)==index['sha256'],'candidate_index_checksum_mismatch')
    try:return [json.loads(line) for line in raw.decode('utf-8').splitlines() if line.strip()]
    except (ValueError,UnicodeError) as exc:raise ArtifactError('invalid_external_candidate_index') from exc


def validate_artifact(artifact,*,base_dir=None):
    schema=json.loads(files('dataparadox').joinpath('schemas/DataParadox_v1.7_RunArtifact.schema.json').read_text())
    try:Draft202012Validator(schema).validate(artifact)
    except SchemaValidationError as exc:raise ArtifactError('schema_validation_failed:'+'.'.join(map(str,exc.absolute_path))) from exc
    records=load_candidates(artifact,base_dir)
    # External records have the exact same record contract as embedded records.
    validator=Draft202012Validator({'$defs':schema['$defs'],'$ref':'#/$defs/candidate'})
    for c in records:
        try:validator.validate(c)
        except SchemaValidationError as exc:raise ArtifactError('candidate_schema_validation_failed') from exc
    candidates=_unique(records,'candidate_id')
    evidence=_unique(artifact['evidence'],'evidence_id')
    witnesses=_unique(artifact['witnesses'],'witness_id')
    findings=_unique(artifact['findings'],'finding_id')
    anchors=_unique(artifact['findings'],'phenomenon_id')
    m=artifact['manifest']
    _require(artifact['candidate_index']['count']==len(records),'index_count_mismatch')
    validate_accounting(m,records)
    _require(m['finding_object_count']==len(findings) and m['evidence_count']==len(evidence),'object_counter_mismatch')
    _require(m['witness_item_count']==len(witnesses)==artifact['claim_flip_summary']['witness_item_count'],'witness_counter_mismatch')
    _require(m['claim_flip_search_status']==artifact['claim_flip_summary']['claim_flip_search_status']==claim_flip_status(m,records),'claim_search_status_mismatch')
    claim=artifact['claim_spec'];threshold=Fraction(claim['minimum_effect']);orientation=1 if claim['relation']=='A_gt_B' else -1
    for c in records:
        key=c['candidate_id'];eids={e['evidence_id'] for e in evidence.values() if e['candidate_id']==key}
        wids={w['witness_id'] for w in witnesses.values() if w['candidate_id']==key}
        _require(set(c['evidence_ids'])==eids and set(c['witness_ids'])==wids,'candidate_bidirectional_reference_mismatch')
        _require((c['claim_flip_observed'] is True)==bool(wids),'claim_flip_witness_equivalence')
        _require((c['terminal_status']=='finding')==bool(eids),'candidate_finding_evidence_mismatch')
        if c['resolution_status']=='not_resolved':_require(c['resolved_analysis_fingerprint'] is None,'fabricated_resolved_frame')
        if eids:_require(c['phenomenon_id'] in anchors,'missing_finding_anchor')
        result=c.get('result',{})
        if c['transform_family']=='stratify' and result.get('subgroup_effects') and artifact['metric_spec']['kind']=='binomial_rate':
            delta=fraction(result['baseline_effect_exact'])
            directions=[sign(fraction(g['effect_exact'])) for g in result['subgroup_effects']]
            count=sum(s==-sign(delta) and sign(delta)!=0 for s in directions)
            math_status='strict_simpson_reversal' if count==len(directions) else ('partial_reversal' if count else 'no_reversal')
            _require(c['math_reversal_status']==math_status,'D01_pure_sign_mismatch')
            for g in result['subgroup_effects']:
                av,bv=fraction(g['A']['value_exact']),fraction(g['B']['value_exact'])
                _require(av-bv==fraction(g['effect_exact']),'subgroup_effect_arithmetic_mismatch')
                for level in ('A','B'):
                    value=g[level]
                    _require(fraction(value['numerator_exact'])/fraction(value['denominator_exact'])==fraction(value['value_exact']),'subgroup_rate_arithmetic_mismatch')
            for level in ('A','B'):
                total=result['baseline_metrics'][level]
                _require(sum((fraction(g[level]['denominator_exact']) for g in result['subgroup_effects']),Fraction(0))==fraction(total['denominator_exact']),'partition_denominator_coverage_mismatch')
                _require(sum((fraction(g[level]['numerator_exact']) for g in result['subgroup_effects']),Fraction(0))==fraction(total['numerator_exact']),'partition_numerator_coverage_mismatch')
            contribution=result['contribution']
            _require(fraction(contribution['within_exact'])+fraction(contribution['composition_exact'])==delta,'decomposition_identity_mismatch')
    for e in evidence.values():
        _require(e['candidate_id'] in candidates and e['phenomenon_id'] in anchors,'dangling_evidence_reference')
        c=candidates[e['candidate_id']]
        _require(c['phenomenon_id']==e['phenomenon_id'],'evidence_anchor_mismatch')
        for wid in e['witness_ids']:
            _require(wid in witnesses and e['evidence_id'] in witnesses[wid]['evidence_ids'],'evidence_witness_reverse_link')
    for w in witnesses.values():
        _require(w['candidate_id'] in candidates,'dangling_witness_candidate')
        c=candidates[w['candidate_id']]
        _require(c.get('baseline_frame_comparability')=='same' and c.get('candidate_reference_claim_status')=='baseline_supported_descriptively','witness_frame_not_comparable')
        _require(artifact['claim_status']=='baseline_supported_descriptively','witness_without_supported_baseline')
        _require('contrasted_effect_exact' in w and orientation*fraction(w['contrasted_effect_exact']) < -threshold,'witness_not_strictly_opposite')
        _require(bool(w['evidence_ids']),'witness_without_evidence')
        for eid in w['evidence_ids']:
            _require(eid in evidence and evidence[eid]['candidate_id']==w['candidate_id'] and w['witness_id'] in evidence[eid]['witness_ids'],'witness_evidence_reverse_link')
    for f in findings.values():
        _require(bool(f['evidence_ids']),'finding_without_evidence')
        for eid in f['evidence_ids']:
            _require(eid in evidence and evidence[eid]['phenomenon_id']==f['phenomenon_id'] and evidence[eid]['candidate_id'] in f['candidate_ids'],'finding_evidence_reference')
        for cid in f['candidate_ids']:_require(cid in candidates and candidates[cid]['phenomenon_id']==f['phenomenon_id'],'finding_candidate_reference')
        _require(set(f['witness_ids'])=={wid for eid in f['evidence_ids'] for wid in evidence[eid]['witness_ids']},'finding_witness_reference')
        _require(f['claim_flip_observed']==bool(f['witness_ids']),'finding_claim_flip_mismatch')
        for related in f.get('related_phenomenon_ids',[]):_require(related['phenomenon_id'] in anchors,'dangling_related_anchor')
    for item in artifact['flip_frontier']['items']+artifact['flip_frontier'].get('pareto_items',[]):
        _require(item['candidate_id'] in candidates and item['witness_id'] in witnesses and witnesses[item['witness_id']]['candidate_id']==item['candidate_id'],'frontier_reference_mismatch')
    for item in artifact['near_miss']['items']:
        _require(item['candidate_id'] in candidates,'near_miss_reference_mismatch')
        c=candidates[item['candidate_id']]
        _require(c.get('baseline_frame_comparability')=='same' and c['terminal_status'] in ('finding','no_finding'),'invalid_near_miss_frame')
        _require('effect_exact' in item,'near_miss_missing_exact_effect')
        oriented=orientation*fraction(item['effect_exact'])
        _require(oriented>=-threshold,'actual_flip_in_near_miss')
        distance=max(Fraction(0),oriented+threshold)
        _require(abs(float(distance)-item['distance_to_opposite_threshold'])<1e-12,'near_miss_distance_mismatch')
    for family,status in artifact['claim_flip_summary']['minimality_status_by_family'].items():
        if status=='proven_within_declared_space':
            materialized=dict(artifact,candidates=records)
            _require(family_complete(materialized,family),'false_minimality_proof')
            _require(any(candidates[w['candidate_id']]['transform_family']==family for w in witnesses.values()),'minimality_without_flip')
    design=artifact['run'].get('fixture_status')=='design_example_not_runtime_output'
    if not design:
        metric=MetricSpec.model_validate(artifact['metric_spec']);cs=ClaimSpec.model_validate(claim);cs.check_metric(metric)
        _require(artifact['run']['claim_fingerprint']==claim_fingerprint(cs,metric),'claim_fingerprint_mismatch')
        _require(artifact['run']['config_fingerprint']==fingerprint(artifact['resolved_config']),'config_fingerprint_mismatch')
        policy=ScanPolicy.model_validate(artifact['resolved_config']['policy'])
        for c in records:
            _require(len(c['split_columns'])==1 and c['split_columns'][0] in cs.allowed_split_columns,'undeclared_split')
            _require(c['transform_family'] in cs.allowed_transformations,'undeclared_transformation')
            parameters=c.get('transform_parameters',{})
            _require(set(parameters)==({'excluded_stratum_key'} if c['transform_family']=='exclude_whole_stratum' else set()),'unapproved_transformation_parameters')
            expected,rules=candidate_identity(artifact['run']['input_fingerprint'],metric,cs,c['split_columns'][0],c['transform_family'],parameters,policy)
            _require(c['candidate_id']==expected and c['planned_frame_rules']==rules,'planned_candidate_identity_mismatch')
        universe=artifact['candidate_universe_definition']
        _require(universe['input_fingerprint']==artifact['run']['input_fingerprint'] and universe['metric_fingerprint']==fingerprint(metric)
                 and universe['claim_fingerprint']==artifact['run']['claim_fingerprint'],'universe_fingerprint_mismatch')
        for w in witnesses.values():
            c=candidates[w['candidate_id']]
            if c['transform_family']=='stratify':
                _require(w['witness_cost']['unit']=='additional_split_column_count' and fraction(w['witness_cost']['value_exact'])==1,'invalid_stratify_cost')
                target=w.get('stratum_key')
            else:
                target=w.get('excluded_stratum_key')
                _require(target==c['transform_parameters']['excluded_stratum_key'],'excluded_category_mismatch')
                steps=[step for step in c.get('population_change_steps',[]) if step.get('operation')=='exclude_whole_stratum']
                _require(len(steps)==1 and steps[0]['category']==target,'not_exactly_one_whole_category_exclusion')
                base=artifact['baseline_metrics'];total=base['A']['support']+base['B']['support']
                _require(fraction(w['witness_cost']['value_exact'])==Fraction(total-w['support_A']-w['support_B'],total),'exclusion_support_cost_mismatch')
            comparisons=[v for v in c.get('evaluated_contrasts',[]) if v['stratum_key']==target]
            _require(len(comparisons)==1 and comparisons[0]['effect_exact']==w['contrasted_effect_exact'],'witness_contrast_value_mismatch')
            _require(w['support_A']==comparisons[0]['support_A'] and w['support_B']==comparisons[0]['support_B'],'witness_support_mismatch')
    return {'schema_status':'valid','reference_status':'valid','accounting_status':'valid',
            'math_status':'checked_from_exact_artifact_values','raw_input_reexecution':'not_run'}
