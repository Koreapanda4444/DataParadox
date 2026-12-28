from fractions import Fraction
from pathlib import Path
import pytest
from dataparadox.configuration import load_config
from dataparadox.engine import audit
from dataparadox.desktop.presentation import ResultPresenter

ROOT = Path(__file__).parents[2]


@pytest.mark.parametrize("threshold,witnesses", [("0", 2), ("0.05", 0), ("0.10", 0)])
def test_three_strict_thresholds_keep_observed_rates(threshold, witnesses):
    claim = load_config(ROOT / "examples/claim_m010.yaml")
    claim["minimum_effect"] = threshold
    result = audit(ROOT / "examples/simpson.csv", load_config(ROOT / "examples/metric.yaml"), claim)
    summary = ResultPresenter(result).summary()
    assert summary["math_statuses"] == ["strict_simpson_reversal"]
    assert summary["counters"]["witness_item_count"] == witnesses
    assert summary["validation_statuses"] == ["not_validated"]
    assert summary["causal_status"] == "not_established"
    exact = summary["baseline_effect_exact"]
    assert Fraction(exact["numerator"], exact["denominator"]) == Fraction(43, 240)
    for group, numerator, denominator in (("A", 57, 80), ("B", 64, 120)):
        values = result["baseline_metrics"][group]
        assert values["numerator_exact"]["numerator"] == numerator
        assert values["denominator_exact"]["numerator"] == denominator


def test_unknown_and_unexecuted_are_not_zero_or_complete():
    artifact = {"artifact_profile": "ranking", "validation_status": "not_validated"}
    summary = ResultPresenter(artifact, trusted_worker=True).summary()
    assert summary["baseline_effect"] is None
    assert summary["counters"]["executed_count"] is None
    assert summary["math_statuses"] == ["not_applicable"]
    assert summary["claim_flip_search_status"] == "not_applicable"
