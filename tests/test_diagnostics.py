from datetime import date,timedelta
import math
import pytest
from dataparadox.diagnostics import TrendSpec,trend_correlation
from dataparadox.api import reproduce_profile


def test_d09_declared_detrending_reduces_synthetic_cotrend(tmp_path):
    p=tmp_path/'trend.csv'
    p.write_text('time,x,y\n'+''.join(f'{date(2026,1,1)+timedelta(days=i)},{i+math.sin(i*.8)},{i+math.cos(i*1.3)}\n' for i in range(40)))
    spec=TrendSpec(time_column='time',x_column='x',y_column='y',input_timezone='UTC')
    r=trend_correlation(p,spec)
    assert r['raw_correlation']>.98 and r['sensitivity_observed']
    assert r['validation_status']=='blocked_missing_design' and r['causal_status']=='not_established'
    assert reproduce_profile(r,p)['reproduction_status']=='matched'


def test_d09_refuses_duplicate_times(tmp_path):
    p=tmp_path/'bad.csv';p.write_text('time,x,y\n'+''.join(f'2026-01-01,{i},{i*2}\n' for i in range(8)))
    with pytest.raises(ValueError):trend_correlation(p,TrendSpec(time_column='time',x_column='x',y_column='y',input_timezone='UTC'))
