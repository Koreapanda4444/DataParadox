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


def test_typed_facts_keep_units_exactness_provenance_and_unknowns():
    import json
    p = ResultPresenter(json.loads((ROOT / "tests/fixtures/desktop-v1/audit.json").read_text()))
    facts = p.facts()
    assert facts.a.text() == "71.25 %"
    assert facts.b.text() == "53.33 %"
    assert facts.effect.text(signed=True) == "+17.92 %p"
    assert facts.effect.exact == Fraction(43, 240)
    assert facts.threshold.text() == "10.00 %p"
    assert facts.effect.source == "/baseline_metrics/effect_exact"
    from dataparadox.desktop.facts import numeric
    assert numeric({"numerator": 0, "denominator": 1}, "%p", "/zero").status == "known"
    assert numeric(None, "%p", "/missing").status == "unknown"
    assert numeric(None, "", "", applicable=False).status == "not_applicable"


@pytest.mark.parametrize("threshold,needle", [("0", "2건"), ("0.05", "정확히"), ("0.10", "5.00 %p")])
def test_explanations_have_sources_and_respect_strict_boundary(threshold, needle):
    from dataparadox.desktop.explanations import explain
    claim = load_config(ROOT / "examples/claim_m010.yaml"); claim["minimum_effect"] = threshold
    p = ResultPresenter(audit(ROOT / "examples/simpson.csv", load_config(ROOT / "examples/metric.yaml"), claim))
    rows = explain(p)
    assert needle in " ".join(row.text for row in rows)
    assert all(row.sources for row in rows)
    assert "causality" in " ".join(row.text for row in explain(p, "en"))


def test_decomposition_requires_attested_exact_identity_and_same_population():
    import json, copy
    from dataparadox.desktop.facts import contribution_facts
    candidate = json.loads((ROOT / "tests/fixtures/desktop-v1/audit.json").read_text())["candidates"][0]
    facts = contribution_facts(candidate)
    assert [f.text(signed=True) for f in facts] == ["-5.00 %p", "+22.92 %p", "+17.92 %p"]
    assert facts[0].exact + facts[1].exact == facts[2].exact
    for field, value in (("identity_verified", False), ("observed_gap_exact", {"numerator": 1, "denominator": 1})):
        broken = copy.deepcopy(candidate); broken["result"]["contribution"][field] = value
        assert contribution_facts(broken) is None
    candidate["result"]["population_changed"] = True
    assert contribution_facts(candidate) is None


def test_scan_explanation_locations_resolve_in_selected_analysis():
    import json
    from dataparadox.desktop.explanations import explain
    analysis=json.loads((ROOT / "tests/fixtures/desktop-v1/audit.json").read_text())
    artifact={"artifact_profile":"scan","analyses":[analysis]}
    p=ResultPresenter(artifact,trusted_worker=True)
    for row in explain(p):
        for source in row.sources:
            node=artifact
            for part in source.strip("/").split("/"):
                node=node[int(part)] if isinstance(node,list) else node[part]
