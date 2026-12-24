import json
from typer.testing import CliRunner
from dataparadox.engine import audit
from dataparadox.report import render_html,summary_view,export_artifact
from dataparadox.reproduction import reproduce
from dataparadox.cli import app
from test_contracts import metric,claim
from test_d01 import simpson
from test_golden import FIXTURES


def test_real_replay_and_missing_changed_input(simpson,tmp_path):
    d,_=simpson;r=audit(d,metric(),claim())
    assert reproduce(r,d.source_path)['reproduction_status']=='matched'
    assert reproduce(r)['reproduction_status']=='blocked'
    changed=tmp_path/'changed.csv';changed.write_bytes(d.source_path.read_bytes()+b'A,easy,1,2\n')
    assert reproduce(r,changed)['reason_code']=='input_fingerprint_mismatch'
    r['run']['execution_environment']['python']='unknown'
    assert reproduce(r,d.source_path)['reproduction_status']=='differed'


def test_json_summary_and_offline_html_are_consistent(simpson,tmp_path):
    d,_=simpson;r=audit(d,metric(),claim(minimum_effect='.1'))
    view=summary_view(r);html=render_html(r)
    assert view['math_findings']==1 and view['witness_items']==0
    assert r['manifest']['claim_flip_search_status'] in html
    assert 'PRIVATE LOCAL' in html and '<script' not in html and 'https://' not in html
    assert 'stratum_key' not in html and 'easy' not in html
    out=tmp_path/'audit.json';export_artifact(r,out)
    assert json.loads(out.read_text())==r


def test_cli_end_to_end_on_actual_document_fixture(tmp_path):
    raw=json.loads((FIXTURES/'DataParadox_v1.7_RunArtifact_Golden_m0.json').read_text())
    m=tmp_path/'metric.json';c=tmp_path/'claim.json';out=tmp_path/'result.json'
    m.write_text(json.dumps(raw['metric_spec']));c.write_text(json.dumps(raw['claim_spec']))
    path=FIXTURES/'DataParadox_v1.7_Simpson_fixture.csv'
    runner=CliRunner()
    result=runner.invoke(app,['audit',str(path),'--metric',str(m),'--claim',str(c),'--output',str(out)])
    assert result.exit_code==0,result.output
    assert json.loads(out.read_text())['manifest']['witness_item_count']==2
    assert runner.invoke(app,['reproduce',str(out),'--data',str(path)]).exit_code==0


def test_detailed_reports_use_complementary_suppression_and_escape(simpson):
    from dataparadox.report import evidence_view,render_markdown
    d,_=simpson;r=audit(d,metric(),claim())
    assert evidence_view(r)['status']=='suppressed_complementary_table'
    markdown=render_markdown(r)
    assert 'Sparse cells' in markdown and 'easy' not in markdown
    r['findings'][0]['subtype']='<img src=x onerror=alert(1)>'
    html=render_html(r)
    assert '<img src=x' not in html and '&lt;img' in html
    assert all(title in markdown for title in ['Summary','Metric & Population','Evidence','Alternatives','Search Coverage','Validity & Limitations','Reproduction'])
