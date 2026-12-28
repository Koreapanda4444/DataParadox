"""Typed, read-only display facts. Canonical decisions are never recomputed."""
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction
from typing import Literal


@dataclass(frozen=True)
class NumericFact:
    exact: Fraction | None
    unit: str
    source: str
    status: Literal["known", "unknown", "not_applicable"] = "known"
    scale: int = 1

    def text(self, signed=False, places=2):
        if self.status != "known" or self.exact is None: return "—"
        value = Decimal(self.exact.numerator) / Decimal(self.exact.denominator) * self.scale
        return format(value, ("+" if signed else "") + "." + str(places) + "f") + (" " + self.unit if self.unit else "")

    @property
    def exact_text(self):
        return str(self.exact.numerator) + "/" + str(self.exact.denominator) if self.exact is not None else "—"


def exact_value(value):
    if not isinstance(value, dict): return None
    try: return Fraction(value["numerator"], value["denominator"])
    except (KeyError, TypeError, ValueError, ZeroDivisionError): return None


def numeric(value, unit, source, *, scale=1, applicable=True):
    exact = exact_value(value)
    return NumericFact(exact, unit, source, "not_applicable" if not applicable else "known" if exact is not None else "unknown", scale)


@dataclass(frozen=True)
class RunFacts:
    a: NumericFact
    b: NumericFact
    effect: NumericFact
    threshold: NumericFact
    metric_kind: str
    levels: tuple
    summary: dict

    @classmethod
    def from_presenter(cls, presenter):
        selected = presenter.selected
        metric = selected.get("metric_spec", {})
        baseline = selected.get("baseline_metrics") or {}
        kind = metric.get("kind", "")
        ratio = kind == "binomial_rate"
        applicable = presenter.is_audit or presenter.is_scan
        base = "/analyses/" + str(presenter.index) if presenter.is_scan else ""
        def group(key):
            return numeric(baseline.get(key, {}).get("value_exact"), "%" if ratio else metric.get("unit", ""),
                base + "/baseline_metrics/" + key + "/value_exact", scale=100 if ratio else 1, applicable=applicable)
        effect = numeric(baseline.get("effect_exact"), "%p" if ratio else metric.get("unit", ""),
            base + "/baseline_metrics/effect_exact", scale=100 if ratio else 1, applicable=applicable)
        raw = presenter.artifact.get("claim_spec", {}).get("minimum_effect")
        try: threshold = Fraction(Decimal(str(raw))) if raw is not None else None
        except (ValueError, ArithmeticError): threshold = None
        claim = NumericFact(threshold, effect.unit, "/claim_spec/minimum_effect",
            "known" if threshold is not None else "unknown" if presenter.is_audit else "not_applicable", effect.scale)
        return cls(group("A"), group("B"), effect, claim, kind, tuple(metric.get("comparison_levels", [])), presenter.summary())
