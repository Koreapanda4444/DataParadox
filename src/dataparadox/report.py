"""Offline reports display validated JSON; they do not compute statistical results."""

from html import escape
import json
from .artifact import validate_artifact
from .configuration import atomic_write


def summary_view(artifact):
    validate_artifact(artifact)
    m=artifact['manifest'];b=artifact.get('baseline_metrics')
    return {'claim_status':artifact['claim_status'],'baseline_metrics':b,
            'math_findings':len([f for f in artifact['findings'] if f['subtype'] in ('strict_simpson_reversal','partial_reversal')]),
            'finding_objects':m['finding_object_count'],'witness_items':m['witness_item_count'],
            'claim_flip_search_status':m['claim_flip_search_status'],'search_status':m['search_status'],
            'candidate_count':m['candidate_count'],'executed_count':m['executed_count'],
            'validation_status':sorted({f.get('validation_status','not_validated') for f in artifact['findings']}) or ['not_validated'],
            'causal_status':'not_established','private_local_output':True}


def _table(headers,rows):
    return '<table><thead><tr>'+''.join('<th scope="col">'+escape(str(h))+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in row)+'</tr>' for row in rows)+'</tbody></table>'


def render_html(artifact):
    view=summary_view(artifact);m=artifact['manifest']
    sections=[]
    sections.append(('Summary',_table(['Measure','Result'],[(k,v) for k,v in view.items() if k!='baseline_metrics'])))
    metric=artifact['metric_spec']
    sections.append(('Metric & Population',_table(['Property','Value'],[(k,metric.get(k)) for k in ('kind','grain','unit','missing_policy')])+
                     '<p>Registered, candidate reference and transformed populations are tracked separately. Conditional contrasts preserve the aggregate value.</p>'))
    # Initial report deliberately omits all subgroup/cost tables when disclosure review is incomplete.
    sections.append(('Evidence',_table(['Mathematical observation','Claim flip','Validation'],[
        (f['subtype'],f['claim_flip_observed'],f.get('validation_status','not_validated')) for f in artifact['findings']])+
                     '<p>Raw rows and subgroup labels/cells are suppressed in the summary. Detailed disclosure policy applies to later reports.</p>'))
    sections.append(('Alternatives',_table(['Transformation family','Minimality'],artifact['claim_flip_summary']['minimality_status_by_family'].items())+
                     '<p>Stratification costs use added split columns. Exclusion costs use removed valid support. Costs across families are not combined.</p>'))
    sections.append(('Search Coverage',_table(['Counter/status','Value'],m.items())))
    sections.append(('Validity & Limitations','<p>Descriptive observations are separate from sampling inference. Causality is not established. Independent confirmation has not been granted by this report.</p>'))
    sections.append(('Reproduction','<p>Use the canonical private JSON artifact and the original input file with <code>dataparadox reproduce ARTIFACT --data INPUT</code>. Data is not embedded.</p>'))
    css='''body{font:16px/1.55 system-ui,sans-serif;color:#e8e4f0;background:#171421;margin:0}main{max-width:1060px;margin:auto;padding:44px 24px}h1{font-size:38px;margin:.2em 0}h2{color:#cfb9ff}section{background:#211c30;border:1px solid #463758;border-radius:14px;padding:22px;margin:22px 0;overflow:auto}table{width:100%;border-collapse:collapse}th,td{padding:10px;text-align:left;border-bottom:1px solid #463758;overflow-wrap:anywhere}th{color:#cfb9ff}nav a{color:#d4c0ff;margin-right:16px}code{font-size:14px}a:focus{outline:3px solid #ffd780}.note{color:#c7bed4}'''
    nav='<nav aria-label="Report sections">'+''.join(f'<a href="#s{i}">{escape(title)}</a>' for i,(title,_) in enumerate(sections))+'</nav>'
    body=''.join(f'<section id="s{i}" aria-labelledby="h{i}"><h2 id="h{i}">{escape(title)}</h2>{content}</section>' for i,(title,content) in enumerate(sections))
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>DataParadox conclusion audit</title><style>'+css+'</style></head><body><main><p class="note">PRIVATE LOCAL ANALYSIS · ARTIFACT 1.7</p><h1>DataParadox</h1><p>Conclusion audit · Evidence, sensitivity and search limits</p>'+nav+body+'</main></body></html>'


def export_artifact(artifact,path):
    from pathlib import Path
    suffix=Path(path).suffix.lower()
    validate_artifact(artifact)
    if suffix=='.json':content=json.dumps(artifact,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
    elif suffix=='.html':content=render_html(artifact)
    else:raise ValueError('supported_output_formats: .json or .html')
    atomic_write(path,content)
