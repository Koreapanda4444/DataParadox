from fractions import Fraction
import pytest
from hypothesis import given, strategies as st
from dataparadox.aggregate import aggregate, comparison, metric_population, baseline_claim_status
from dataparadox.data import load_dataset
from dataparadox.numeric import NumericError
from dataparadox.population import baseline_frame
from test_contracts import metric,claim


def dataset(tmp_path,rows):
    p=tmp_path/'x.csv';p.write_text('group,x,n\n'+rows)
    d=load_dataset(p)
    return d,metric_population(d,baseline_frame(d,[]),metric())


def test_arbitrary_precision_before_accumulation(tmp_path):
    big=10**40
    d,(f,a)=dataset(tmp_path,f'A,{big},{big+1}\nA,{big},{big+1}\nB,1,2\n')
    av,bv,delta=comparison(aggregate(f.frame,metric()),['A','B'])
    assert av.numerator==2*big and delta==Fraction(big,big+1)-Fraction(1,2)


@pytest.mark.parametrize('rows',['A,1,0\nB,1,2\n','A,2,1\nB,1,2\n','A,-1,2\nB,1,2\n','A,NaN,2\nB,1,2\n','A,1.5,2\nB,1,2\n'])
def test_invalid_counts_never_partially_sum(tmp_path,rows):
    with pytest.raises(NumericError): dataset(tmp_path,rows)


def test_null_only_zero_and_real_zero_are_distinct(tmp_path):
    d,(f,a)=dataset(tmp_path,'A,,2\nA,0,0\nB,0,3\n')
    assert a['valid_row_count']==1
    assert a['excluded_reasons']=={'missing_metric_pair':1,'zero_zero_uninformative_row':1}
    with pytest.raises(NumericError): comparison(aggregate(f.frame,metric()),['A','B'])


@given(st.integers(1,10**30), st.integers(1,10**30))
def test_exact_cross_product_oracle(n,m):
    # Threshold comparison uses exact rationals even beyond Int64 products.
    delta=Fraction(n-1,n)-Fraction(m-1,m)
    assert (delta>0)==((n-1)*m>(m-1)*n)


@pytest.mark.parametrize('delta,threshold,status',[(Fraction(1,20),'0.1','not_satisfied_at_baseline'),(Fraction(-11,100),'0.1','contradicted_at_baseline'),(Fraction(1,10),'0.1','not_satisfied_at_baseline'),(Fraction(0),'0','not_satisfied_at_baseline')])
def test_claim_boundaries(delta,threshold,status):
    assert baseline_claim_status(delta,claim(minimum_effect=threshold))==status
