"""Versioned identities: hashes identify contracts, never statistical equivalence."""

import hashlib
import json
from decimal import Decimal
from fractions import Fraction
from pydantic import BaseModel

VERSION = "1.7"


def normalize(value):
    if isinstance(value, BaseModel):
        return normalize(value.model_dump(mode="json"))
    if isinstance(value, dict):
        return {str(k): normalize(v) for k, v in sorted(value.items())}
    if isinstance(value, (tuple, list)):
        return [normalize(v) for v in value]
    if isinstance(value, Fraction):
        return {"numerator": value.numerator, "denominator": value.denominator}
    if isinstance(value, Decimal):
        return format(value, "f")
    return value


def canonical(value) -> str:
    return json.dumps(normalize(value), ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def fingerprint(value) -> str:
    return "sha256:" + hashlib.sha256(canonical(value).encode()).hexdigest()


def byte_fingerprint(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def claim_fingerprint(claim, metric) -> str:
    semantic = claim.model_dump(mode="json", exclude={"claim_id"})
    for field in ("allowed_transformations", "allowed_split_columns"):
        semantic[field] = sorted(set(semantic[field]))
    return fingerprint({"version": VERSION, "claim": semantic, "metric": metric})


def candidate_identity(input_fingerprint, metric, claim, split, family, parameters, policy):
    rules = {
        "registered_baseline_rule_fingerprint": fingerprint({"filters": claim.baseline_population_filters, "metric": metric}),
        "candidate_reference_rule": "apply_confirmed_split_missing_policy",
        "transformed_frame_rule": "identity_for_stratify" if family == "stratify" else "exclude_exactly_one_whole_category",
        "missing_split_policy": claim.missing_split_policy,
    }
    identifier = fingerprint({"version": VERSION, "input": input_fingerprint, "metric": metric,
                              "claim": claim_fingerprint(claim, metric), "split": split,
                              "family": family, "parameters": parameters, "rules": rules,
                              "eligibility": {"category_limit": policy.max_categories_per_split,
                                              "min_support": policy.min_denominator_for_computation}})
    return identifier, rules
