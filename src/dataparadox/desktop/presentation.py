"""Read-only projections of validated artifacts. Values and decisions come from the core."""

from .services import validate_result_artifact


def exact_text(value):
    if isinstance(value,dict) and 'numerator' in value and 'denominator' in value:return f"{value['numerator']} / {value['denominator']}"
    return '—'


def display_number(value):
    return format(value,'.8g') if isinstance(value,float) else '—' if value is None else str(value)


class ResultPresenter:
    def __init__(self,artifact,*,trusted_worker=False):
        if not trusted_worker:validate_result_artifact(artifact)
        self.artifact=artifact;self.index=0
    @property
    def is_scan(self):return self.artifact.get('artifact_profile')=='scan'
    @property
    def is_audit(self):return self.artifact.get('artifact_profile') is None
    @property
    def analyses(self):return self.artifact['analyses'] if self.is_scan else [self.artifact]
    @property
    def selected(self):return self.analyses[self.index] if self.analyses else {}
    def select(self,index):
        if not 0<=index<len(self.analyses):raise ValueError('analysis_index_out_of_range')
        self.index=index
    def summary(self):
        selected=self.selected;manifest=selected.get('manifest',{});baseline=selected.get('baseline_metrics') or {}
        math_statuses=list(dict.fromkeys(c['math_reversal_status'] for c in selected.get('candidates',[]) if c.get('math_reversal_status')))
        validations=list(dict.fromkeys(f.get('validation_status','not_validated') for f in selected.get('findings',[])))
        return {'profile':self.artifact.get('artifact_profile','audit'),'metric_id':selected.get('metric_spec',{}).get('metric_id',''),
                'claim_status':self.artifact.get('claim_status','not_applicable_scan' if self.is_scan else 'not_applicable'),
                'baseline_effect':baseline.get('effect_delta',self.artifact.get('baseline_effect')),
                'baseline_effect_exact':baseline.get('effect_exact',self.artifact.get('baseline_effect_exact')),
                'threshold':self.artifact.get('claim_spec',{}).get('minimum_effect'),
                'relation':self.artifact.get('claim_spec',{}).get('relation'),
                'math_statuses':math_statuses or ['not_evaluated' if self.is_audit or self.is_scan else 'not_applicable'],
                'claim_flip_search_status':manifest.get('claim_flip_search_status','not_applicable'),
                'validation_statuses':validations or [self.artifact.get('validation_status','not_validated')],
                'causal_status':'not_established','manifest':manifest,
                'counters':{key:manifest.get(key) for key in ('finding_object_count','finding_count','candidate_count','executed_count','witness_item_count')},
                'unit':selected.get('metric_spec',{}).get('unit',''),
                'specialized_status':self.artifact.get('status',self.artifact.get('diagnostic',{}).get('status'))}
    def facts(self):
        from .facts import RunFacts
        return RunFacts.from_presenter(self)
    def candidates(self):return self.selected.get('candidates',[])
    def findings(self):return self.selected.get('findings',[])
    def evidence(self):return self.selected.get('evidence',[])
