"""Explicit, conservative sharing: local canonical artifacts are never auto-published."""

from html import escape
import io
import json
from pathlib import Path
from uuid import uuid4
import zipfile

from .artifact import validate_artifact
from .configuration import atomic_write
from .contracts import Contract
from .report import evidence_view


class SharePolicy(Contract):
    explicit_export_request:bool=False
    disclosure_context_confirmed:bool=False
    data_classification:str='unknown'
    minimum_group_support:int=30
    allow_derived_statuses:bool=False


SAFE_SUBTYPES={'strict_simpson_reversal','partial_reversal','mean_difference_reversal','partial_mean_difference_reversal',
               'directional_heterogeneity','effect_variation','estimand_changed','scenario_sign_instability',
               'outlier_or_unit_influence','population_change_contrast'}


def redact_for_sharing(artifact,policy):
    validate_artifact(artifact)
    policy=policy if isinstance(policy,SharePolicy) else SharePolicy.model_validate(policy)
    reasons=[]
    if not policy.explicit_export_request:reasons.append('explicit_share_request_required')
    if not policy.disclosure_context_confirmed or policy.data_classification not in ('synthetic','reviewed_aggregate'):
        reasons.append('disclosure_context_unverified')
    if not policy.allow_derived_statuses:reasons.append('derived_status_disclosure_not_approved')
    if policy.minimum_group_support<2:reasons.append('invalid_support_policy')
    if artifact['claim_spec']['baseline_population_filters']:reasons.append('filter_context_requires_separate_disclosure_review')
    if evidence_view(artifact,policy.minimum_group_support)['status']!='displayable_local_aggregates':reasons.append('sparse_or_complementary_disclosure_risk')
    if reasons:return {'share_status':'blocked_policy','reason_codes':reasons,'output_created':False}
    public_ids={f['finding_id']:str(uuid4()) for f in artifact['findings']}
    output={'export_profile':'share_redacted','share_status':'allowed_under_declared_policy','redaction_status':'summary_metadata_only',
            'source_artifact_schema_version':'1.7','shared_artifact_schema_version':'1.7-summary',
            'reproduction_status':'redacted_nonreplayable','included_raw_data':False,
            'summary':{'claim_status':artifact['claim_status'],'claim_flip_search_status':artifact['manifest']['claim_flip_search_status'],
                       'causal_status':'not_established','validation_status':'descriptive_summary_only'},
            'findings':[{'public_finding_id':public_ids[f['finding_id']],
                         'observation_type':f['subtype'] if f['subtype'] in SAFE_SUBTYPES else 'descriptive_observation',
                         'claim_flip_observed':f['claim_flip_observed']} for f in artifact['findings']],
            'omitted_categories':['raw_rows','counts_and_effects','subgroup_labels','column_names','filter_constants',
                                  'source_and_contract_hashes','local_paths','holdout_and_lineage','candidate_and_evidence_ids',
                                  'frontier_and_near_miss_values'],
            'disclosure_policy':{'data_classification':policy.data_classification,'support_review_applied':True},
            'limitations':['This derived summary cannot reproduce the private analysis.','Declared disclosure context remains the data owner responsibility.']}
    return output


def export_shared(artifact,path,policy):
    result=redact_for_sharing(artifact,policy)
    if result['share_status']=='blocked_policy':return result
    suffix=Path(path).suffix.lower()
    raw=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
    rows=[('Claim',result['summary']['claim_status']),('Search',result['summary']['claim_flip_search_status']),
          ('Reproduction','redacted_nonreplayable'),('Causality','not_established')]
    markdown='# DataParadox shared summary\n\nRedacted, nonreplayable derived output.\n\n| Field | Status |\n| --- | --- |\n'+''.join(f'| {k} | {v} |\n' for k,v in rows)
    html='<!doctype html><html lang="en"><meta charset="utf-8"><title>DataParadox shared summary</title><main><h1>Shared summary</h1><p>Redacted, nonreplayable derived output.</p><dl>'+''.join('<dt>'+escape(k)+'</dt><dd>'+escape(v)+'</dd>' for k,v in rows)+'</dl></main></html>'
    if suffix=='.json':content=raw
    elif suffix=='.md':content=markdown
    elif suffix=='.html':content=html
    elif suffix=='.zip':
        stream=io.BytesIO()
        with zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_DEFLATED) as archive:
            for name,value in [('shared_summary.json',raw),('shared_summary.md',markdown),('shared_summary.html',html)]:archive.writestr(name,value)
        content=stream.getvalue()
    else:raise ValueError('unsupported_shared_output_format')
    atomic_write(path,content)
    return {'share_status':result['share_status'],'output_created':True,'reproduction_status':'redacted_nonreplayable'}
