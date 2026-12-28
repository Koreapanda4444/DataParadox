"""Bilingual explanations with canonical locations for every statement."""
from dataclasses import dataclass
from .facts import numeric


@dataclass(frozen=True)
class Explanation:
    key: str
    text: str
    sources: tuple[str, ...]
    candidate_id: str | None = None
    stratum_key: str | None = None


def explain(presenter, language="ko"):
    en = language == "en"; facts = presenter.facts(); summary = facts.summary; out = []
    base='/analyses/'+str(presenter.index) if presenter.is_scan else ''
    def add(key, ko, english, sources, candidate=None, stratum=None):
        out.append(Explanation(key, english if en else ko, tuple(sources), candidate, stratum))
    if facts.effect.status == "known":
        add("baseline", f"전체 A {facts.a.text()}, B {facts.b.text()}. 차이는 {facts.effect.text(signed=True)}입니다.",
            f"Overall A {facts.a.text()}, B {facts.b.text()}. The difference is {facts.effect.text(signed=True)}.",
            (facts.a.source, facts.b.source, facts.effect.source))
    if "strict_simpson_reversal" in summary["math_statuses"]:
        candidate = next((c for c in presenter.candidates() if c.get("math_reversal_status") == "strict_simpson_reversal"), {})
        add("reversal", "전체와 조건별 비교 방향이 반대입니다. 이 수학적 역전은 주장 임계값 판정과 별개입니다.",
            "The overall and conditional comparisons point in opposite directions. This mathematical reversal is separate from the claim threshold.",
            (base+"/candidates/"+str(presenter.candidates().index(candidate))+"/math_reversal_status",), candidate.get("candidate_id"))
    count = summary["counters"]["witness_item_count"]
    if facts.threshold.status == "known" and count is not None:
        add("threshold", f"반대 방향으로 {facts.threshold.text()}를 엄격히 넘은 주장 역전 사례는 {count}건입니다.",
            f"{count} claim-flip items strictly exceed {facts.threshold.text()} in the opposite direction.",
            (facts.threshold.source, base+"/manifest/witness_item_count"))
        items = presenter.selected.get("near_miss", {}).get("items", [])
        for index, item in enumerate(items[:1]):
            distance = numeric(item.get("distance_exact"), facts.effect.unit, base+"/near_miss/items/" + str(index) + "/distance_exact", scale=facts.effect.scale)
            if distance.status != "known": continue
            text = ("기준 경계에 정확히 닿았으며, 엄격히 넘지 않아 주장 역전으로 승격하지 않습니다." if distance.exact == 0
                else f"표시한 평가 사례는 반대 기준까지 {distance.text()}가 남아 있으며, 경계를 엄격히 넘어야 합니다.")
            english = ("An evaluated item exactly reaches the boundary; equality is not a strict claim flip." if distance.exact == 0
                else f"The displayed evaluated item remains {distance.text()} from the opposite boundary; it must strictly exceed it.")
            add("near", text, english, (distance.source,), item.get("candidate_id"), str(item["stratum_key"]) if "stratum_key" in item else None)
    manifest = summary["manifest"]
    if manifest:
        complete = manifest.get("exhaustive_within_declared_space") is True and manifest.get("partial_search") is not True
        add("scope", "선언한 탐색 공간 안에서 평가를 완료했습니다. 공간 밖의 부재를 증명하지 않습니다." if complete else
            "탐색이 불완전하거나 보류된 항목이 있습니다. 평가한 범위 밖의 미발견을 단정할 수 없습니다.",
            "Evaluation is complete within the declared space only; absence outside that space is not established." if complete else
            "Search is incomplete or contains deferred items. No absence claim extends beyond evaluated candidates.",
            (base+"/manifest/exhaustive_within_declared_space", base+"/manifest/partial_search"))
    add("validation", "통계 검증 상태와 인과관계는 탐색 결과와 독립적입니다. 관측된 역전만으로 인과관계를 확정하지 않습니다.",
        "Statistical validation and causality are independent of search. An observed reversal does not establish causality.",
        (base+"/findings",) if presenter.is_audit or presenter.is_scan else ("/causal_status",))
    return out
