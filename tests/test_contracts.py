from decimal import Decimal
from fractions import Fraction

import pytest
from pydantic import ValidationError
from dataparadox.contracts import ClaimRegistration, ClaimSpec, FilterNode, MetricSpec, ScanPolicy
from dataparadox.identity import candidate_identity, claim_fingerprint


def metric(**kw):
    return MetricSpec(**({"metric_id":"rate", "grain":"aggregated", "kind":"binomial_rate",
                         "numerator":"x", "denominator":"n", "comparison_column":"group",
                         "comparison_levels":["A","B"], "unit":"proportion"} | kw))


def claim(**kw):
    return ClaimSpec(**({"claim_id":"test", "metric_id":"rate", "comparison_levels":["A","B"],
                        "relation":"A_gt_B", "allowed_split_columns":["s"]} | kw))


@pytest.mark.parametrize("threshold", ["-1", "NaN", "Infinity", True, "not-a-number"])
def test_invalid_threshold(threshold):
    with pytest.raises(ValidationError):
        claim(minimum_effect=threshold)


def test_decimal_and_registration_identity():
    a, b = claim(minimum_effect="0.1000"), claim(claim_id="new", minimum_effect=Decimal("0.1"))
    assert a.minimum_effect == b.minimum_effect == "0.1"
    assert Fraction(a.minimum_effect) == Fraction(1, 10)
    fp = claim_fingerprint(a, metric())
    assert fp == claim_fingerprint(b, metric())
    assert ClaimRegistration(claim_fingerprint=fp).claim_registration_id != ClaimRegistration(claim_fingerprint=fp).claim_registration_id


@pytest.mark.parametrize("kw", [{"denominator":None}, {"comparison_levels":["A","A"]}, {"extra":"code"}, {"sample_weight":"w","frequency_weight":"f"}])
def test_metric_invalid(kw):
    with pytest.raises(ValidationError): metric(**kw)


def test_kind_specific_fields_and_claim_match():
    m = metric(kind="arithmetic_mean", numerator=None, denominator=None, value_sum="sum", observation_count="count")
    assert m.value_sum == "sum"
    with pytest.raises(ValueError): claim(comparison_levels=["B","A"]).check_metric(m)
    assert candidate_identity("sha256:test", metric(), claim(), "s", "stratify", {}, ScanPolicy()) == candidate_identity("sha256:test", metric(), claim(), "s", "stratify", {}, ScanPolicy())


@pytest.mark.parametrize("node", [{"op":"exec","value":"print(1)"}, {"op":"not","children":[]}, {"op":"eq","column":"x","value":{"sql":"drop"}}])
def test_filter_ast_rejects_code(node):
    with pytest.raises(ValidationError): FilterNode(**node)


def test_exponent_thresholds_use_plain_decimal_serialization():
    assert claim(minimum_effect="1e3").minimum_effect == "1000"
    assert claim(minimum_effect="0e5").minimum_effect == "0"
    assert claim(minimum_effect="1e-5").minimum_effect == "0.00001"
