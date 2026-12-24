import pytest
from dataparadox.temporal import compare_time_windows,TemporalSpec,TimeWindow
from test_contracts import metric


@pytest.fixture
def timed(tmp_path):
    p=tmp_path/'time.csv';p.write_text('group,s,x,n,time\nA,e,90,100,2026-01-01\nB,e,70,100,2026-01-01\nA,h,20,100,2026-02-01\nB,h,30,100,2026-02-01\n')
    return p


def spec(**changes):
    return TemporalSpec(**({'time_column':'time','input_timezone':'Asia/Seoul','baseline_start':'2026-01-01','baseline_end_exclusive':'2026-03-01',
                           'windows':[TimeWindow(window_id='feb',start='2026-02-01',end_exclusive='2026-03-01')]}|changes))


def test_declared_window_reverses_and_reexecutes_exactly(timed):
    r=compare_time_windows(timed,metric(time_column='time'),spec())
    assert r['baseline_effect']>0 and r['windows'][0]['effect_delta']<0 and r['windows'][0]['sign_changed']
    assert r['validation_status']=='blocked_missing_design' and r['minimality_status'].startswith('not_supported')
    assert r==compare_time_windows(timed,metric(time_column='time'),spec())


def test_short_or_outside_window_is_rejected(timed):
    with pytest.raises(ValueError):compare_time_windows(timed,metric(),spec(windows=[TimeWindow(window_id='bad',start='2025-12-01',end_exclusive='2026-02-01')]))
    with pytest.raises(ValueError):compare_time_windows(timed,metric(),spec(minimum_window_days=40))


def test_d06_preserves_pooled_support_and_labels_changed_estimands(timed):
    from dataparadox.temporal import compare_aggregation_grains
    r=compare_aggregation_grains(timed,metric(),spec(),['day','month'])
    assert all(s['pooled_aggregation_preserved'] and not s['pooled_estimand_changed'] for s in r['summaries'])
    assert all(s['equal_period_estimand_changed'] for s in r['summaries'])
    assert all(s['pooled_effect_exact']==r['baseline_effect_exact'] for s in r['summaries'])
    assert r==compare_aggregation_grains(timed,metric(),spec(),['day','month'])


def test_timezone_data_is_available_without_an_os_iana_database():
    import zoneinfo
    from datetime import datetime,timedelta
    previous=zoneinfo.TZPATH
    try:
        zoneinfo.reset_tzpath(())
        assert zoneinfo.ZoneInfo.no_cache('Asia/Seoul').utcoffset(datetime(2026,1,1))==timedelta(hours=9)
    finally:zoneinfo.reset_tzpath(previous)
