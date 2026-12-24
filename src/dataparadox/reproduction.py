"""Actual replay is distinct from artifact structure validation."""

import json
from pathlib import Path
from .artifact import validate_artifact,load_candidates
from .contracts import MetricSpec,ClaimSpec,ScanPolicy
from .data import load_dataset,ParseOptions
from .engine import audit,execution_environment


def comparable_result(artifact):
    result={key:artifact[key] for key in ('claim_status','baseline_metrics','candidate_universe_definition','manifest','candidates','evidence','witnesses','claim_flip_summary','flip_frontier','near_miss')}
    result['findings']=[{k:v for k,v in f.items() if k!='finding_id'} for f in artifact['findings']]
    return result


def reproduce(artifact,data=None,*,base_dir=None):
    try:validation=validate_artifact(artifact,base_dir=base_dir)
    except (ValueError,KeyError,OSError) as exc:return {'reproduction_status':'blocked','reason_code':'artifact_integrity_error','detail':str(exc)}
    if artifact['run'].get('fixture_status')=='design_example_not_runtime_output':
        return {'reproduction_status':'blocked','reason_code':'design_fixture_is_not_runtime_replay'}
    if data is None:return {'reproduction_status':'blocked','reason_code':'original_input_required','validation':validation}
    try:
        config=artifact['resolved_config']
        dataset=load_dataset(data,ParseOptions.model_validate(config['parse_options']))
        if dataset.input_fingerprint!=artifact['run']['input_fingerprint']:
            return {'reproduction_status':'blocked','reason_code':'input_fingerprint_mismatch'}
        if artifact['run']['engine_version']!=__import__('dataparadox').__version__:
            return {'reproduction_status':'blocked','reason_code':'engine_version_mismatch'}
        replay=audit(dataset,MetricSpec.model_validate(config['metric_spec']),ClaimSpec.model_validate(config['claim_spec']),
                     ScanPolicy.model_validate(config['policy']))
        materialized=dict(artifact,candidates=load_candidates(artifact,base_dir))
        left=comparable_result(materialized);right=comparable_result(replay)
        differences=[key for key in left if left[key]!=right[key]]
        environment_changed=artifact['run']['execution_environment']!=execution_environment()
        return {'reproduction_status':'differed' if differences or environment_changed else 'matched',
                'differing_fields':differences,'environment_changed':environment_changed,
                'reexecuted':True,'input_fingerprint_verified':True,'validation':validation}
    except (ValueError,KeyError,OSError) as exc:
        return {'reproduction_status':'blocked','reason_code':'reexecution_error','detail':str(exc)}
