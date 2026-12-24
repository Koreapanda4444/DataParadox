from pathlib import Path
import pytest
from dataparadox.desktop.services import DesktopService,validate_result_artifact
from dataparadox.desktop.protocol import AnalysisPayload,JobEvent
from dataparadox.desktop.inputs import inspect_input
from dataparadox.configuration import load_config

ROOT=Path(__file__).parents[2]


def test_adapter_uses_core_exact_results_and_typed_events():
    source=inspect_input(ROOT/'examples/simpson.csv');reference={k:source[k] for k in ('source_path','input_fingerprint','parse_options')}
    metric=load_config(ROOT/'examples/metric.yaml');claim=load_config(ROOT/'examples/claim_m010.yaml')
    events=[];result=DesktopService().analyze({'source':reference,'mode':'audit','metric':metric,'claim':claim},progress=lambda phase,**counts:events.append((phase,counts)))
    validate_result_artifact(result)
    assert result['candidates'][0]['math_reversal_status']=='strict_simpson_reversal' and result['manifest']['witness_item_count']==0
    assert [item[0] for item in events][0]=='loading' and events[-1][0]=='validating'
    assert all('source_path' not in counts for _,counts in events)
    with pytest.raises(ValueError):JobEvent(job_id='x',sequence=0,event='progress')
