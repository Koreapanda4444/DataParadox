from pathlib import Path
from dataparadox.engine import audit
from dataparadox.configuration import load_config
from dataparadox.desktop.presentation import ResultPresenter
from dataparadox.desktop.overview import OverviewPage

ROOT=Path(__file__).parents[2]


def test_summary_does_not_equate_mathematical_reversal_to_claim_flip():
    result=audit(ROOT/'examples/simpson.csv',load_config(ROOT/'examples/metric.yaml'),load_config(ROOT/'examples/claim_m010.yaml'))
    summary=ResultPresenter(result).summary()
    assert summary['math_statuses']==['strict_simpson_reversal']
    assert summary['counters']['witness_item_count']==0 and summary['claim_flip_search_status']=='no_flip_within_declared_space'
    assert summary['validation_statuses']==['not_validated'] and summary['threshold']=='0.1'
    assert summary['baseline_effect_exact']=={'numerator':43,'denominator':240}
