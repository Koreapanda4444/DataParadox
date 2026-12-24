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


def test_specialized_replay_uses_original_parsing_and_source_changes_block(tmp_path):
    from dataparadox.desktop.exports import export_result
    p=tmp_path/'semi.csv';p.write_text('entity;value\na;1\nb;2\n')
    metadata=inspect_input(p,{'separator':';'});ref={k:metadata[k] for k in ('source_path','input_fingerprint','parse_options')}
    service=DesktopService()
    configs={'ranking':{'baseline':{'a':1,'b':2},'scenarios':{'review':{'a':2,'b':1}},'post_hoc':True},'multiple_testing':{'tests':[{'test_id':'one','pvalue':.01}],'declared_ids':['one'],'method':'holm','predeclared':True}}
    for mode,config in configs.items():
        artifact=service.analyze({'source':ref,'mode':mode,'config':config})
        assert service.reproduce_result(artifact,ref)['reproduction_status']=='matched'
        export_result(artifact,tmp_path/(mode+'.html'))
        assert artifact['causal_status']=='not_established'
    p.write_text('entity;value\na;99\n')
    assert service.reproduce_result(artifact,ref)['reproduction_status']=='blocked'
