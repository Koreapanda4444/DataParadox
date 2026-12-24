"""Validated JSON is the only source of report numbers and statuses."""

from html import escape
import json
from pathlib import Path
from .artifact import validate_artifact
from .configuration import atomic_write


def summary_view(artifact):
    validate_artifact(artifact)
    m=artifact['manifest']
    return {'claim_status':artifact['claim_status'],'baseline_metrics':artifact.get('baseline_metrics'),
            'math_findings':len([f for f in artifact['findings'] if f['subtype'] in ('strict_simpson_reversal','partial_reversal','mean_difference_reversal','partial_mean_difference_reversal')]),
            'finding_objects':m['finding_object_count'],'witness_items':m['witness_item_count'],
            'claim_flip_search_status':m['claim_flip_search_status'],'search_status':m['search_status'],
            'candidate_count':m['candidate_count'],'executed_count':m['executed_count'],
            'validation_status':sorted({f.get('validation_status','not_validated') for f in artifact['findings']}) or ['not_validated'],
            'causal_status':'not_established','private_local_output':True}


def evidence_view(artifact,minimum_cell_support=30):
    """Suppress the whole linked table when a sparse cell could be reconstructed."""
    rows=[g for c in artifact['candidates'] for g in c.get('result',{}).get('subgroup_effects',[])]
    baseline=artifact.get('baseline_metrics')
    sparse=any(min(g['A']['support'],g['B']['support'])<minimum_cell_support for g in rows)
    if baseline and min(baseline['A']['support'],baseline['B']['support'])<minimum_cell_support:sparse=True
    if any(min(w['support_A'],w['support_B'])<minimum_cell_support for w in artifact['witnesses']):sparse=True
    if sparse:
        return {'status':'suppressed_complementary_table','reason':'Sparse cells and all related numeric tables are suppressed together.',
                'baseline_rows':([[g,baseline[g]['value'],baseline[g]['support']] for g in ('A','B')] if baseline and min(baseline['A']['support'],baseline['B']['support'])>=minimum_cell_support else []),
                'subgroups':[],'contributions':[],'alternatives':[]}
    return {'status':'displayable_local_aggregates','baseline_rows':[] if not baseline else [[g,baseline[g]['value'],baseline[g]['support']] for g in ('A','B')],
            'subgroups':[[f'Stratum {i+1}',g['A']['value'],g['B']['value'],g['effect_delta'],g['A']['support'],g['B']['support']] for i,g in enumerate(rows)],
            'contributions':[[f'Stratum {i+1}',g['share_A'],g['share_B'],g['within_contribution'],g['composition_contribution']] for i,g in enumerate(rows)],
            'alternatives':[[w['flip_type'],w['witness_cost']['unit'],w['witness_cost']['value'],w['contrasted_effect_delta'],w['support_A'],w['support_B']] for w in artifact['witnesses']]}


def report_sections(artifact):
    view=summary_view(artifact);details=evidence_view(artifact);metric=artifact['metric_spec']
    sections=[('Summary',[('Measure','Result')]+[(k,v) for k,v in view.items() if k!='baseline_metrics'],None),
              ('Metric & Population',[('Property','Value')]+[(k,metric.get(k)) for k in ('kind','grain','unit','missing_policy')],
               'Registered, candidate reference and transformed populations are separate. Conditional contrasts preserve the aggregate value.'),
              ('Evidence',[('Mathematical observation','Claim flip','Validation')]+[(f['subtype'],f['claim_flip_observed'],f.get('validation_status','not_validated')) for f in artifact['findings']],
               'Raw rows and original subgroup labels are omitted. '+details.get('reason','Displayed aggregates are private local results.')),
              ('Alternatives',[('Transformation family','Minimality')]+list(artifact['claim_flip_summary']['minimality_status_by_family'].items()),
               'Added split columns and removed support fractions have different cost units; costs across families are not combined.'),
              ('Search Coverage',[('Counter/status','Value')]+list(artifact['manifest'].items()),None),
              ('Validity & Limitations',None,'Descriptive observations and sampling inference are separate. Causality is not established. Independent confirmation has not been granted by this report.'),
              ('Reproduction',None,'Use the canonical private JSON and original input: dataparadox reproduce ARTIFACT --data INPUT. Raw data is not embedded.')]
    if details['baseline_rows']:
        sections.append(('Baseline metrics',[('Group','Value','Valid support')]+details['baseline_rows'],None))
        sections[0][1].append(('Baseline effect',artifact['baseline_metrics']['effect_delta']))
    risks=' '.join(risk['detector_id']+': '+risk['message'] for risk in artifact.get('interpretation_risks',[]))
    title,table,note=sections[5];sections[5]=(title,table,note+' '+risks)
    if details['status']=='displayable_local_aggregates':
        sections.extend([('Conditional metrics',[('Stratum','A','B','Difference','Support A','Support B')]+details['subgroups'],None),
                         ('Contribution drilldown',[('Stratum','Share A','Share B','Within contribution','Composition contribution')]+details['contributions'],
                          'The symmetric decomposition is arithmetic, not causal.'),
                         ('Witness details',[('Contrast','Cost unit','Cost','Effect','Support A','Support B')]+details['alternatives'],None)])
    return sections


def _html_table(data):
    headers,*rows=data
    return '<table><thead><tr>'+''.join('<th scope="col">'+escape(str(h))+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table>'


def render_html(artifact):
    sections=report_sections(artifact)
    css='body{font:16px/1.55 system-ui,sans-serif;color:#e8e4f0;background:#171421;margin:0}main{max-width:1060px;margin:auto;padding:44px 24px}h1{font-size:38px;margin:.2em 0}h2{color:#cfb9ff}section{background:#211c30;border:1px solid #463758;border-radius:14px;padding:22px;margin:22px 0;overflow:auto}table{width:100%;border-collapse:collapse}th,td{padding:10px;text-align:left;border-bottom:1px solid #463758;overflow-wrap:anywhere}th{color:#cfb9ff}nav a{color:#d4c0ff;margin-right:16px}a:focus{outline:3px solid #ffd780}.note{color:#c7bed4}'
    nav='<nav aria-label="Report sections">'+''.join(f'<a href="#s{i}">{escape(title)}</a>' for i,(title,_,_) in enumerate(sections))+'</nav>'
    body=''.join(f'<section id="s{i}" aria-labelledby="h{i}"><h2 id="h{i}">{escape(title)}</h2>'+(_html_table(table) if table else '')+
                 ('<p>'+escape(note)+'</p>' if note else '')+'</section>' for i,(title,table,note) in enumerate(sections))
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DataParadox conclusion audit</title><style>'+css+'</style></head><body><main><p class="note">PRIVATE LOCAL ANALYSIS · ARTIFACT 1.7</p><h1>DataParadox</h1><p>Conclusion audit · Evidence, sensitivity and search limits</p>'+nav+body+'</main></body></html>'


def render_markdown(artifact):
    def text(value):return str(value).replace('|','\\|').replace('\n',' ')
    def table(data):
        headers,*rows=data
        return '| '+' | '.join(map(text,headers))+' |\n| '+' | '.join('---' for _ in headers)+' |\n'+''.join('| '+' | '.join(map(text,row))+' |\n' for row in rows)
    return '# DataParadox conclusion audit\n\nPRIVATE LOCAL ANALYSIS · ARTIFACT 1.7\n\n'+''.join(
        '## '+title+'\n\n'+(table(data)+'\n' if data else '')+(note+'\n' if note else '')+'\n' for title,data,note in report_sections(artifact))


def export_artifact(artifact,path):
    suffix=Path(path).suffix.lower();validate_artifact(artifact)
    if suffix=='.json':content=json.dumps(artifact,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    elif suffix=='.html':content=render_html(artifact)
    elif suffix=='.md':content=render_markdown(artifact)
    else:raise ValueError('supported_output_formats: .json, .html, .md')
    atomic_write(path,content)
