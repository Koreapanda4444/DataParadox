# DataParadox

## DataParadox Desktop 1.0.0

[Verified release and complete acceptance report](docs/desktop/FINAL_REPORT.md) · 164 tests passed; native Windows installation, all analysis modes, upgrade and reinstall verified.

Native PySide6 local desktop product: projects, CSV/Parquet, explicit metric/Claim setup, isolated analysis, evidence/charts, alternatives/coverage, history, reports and actual replay. The engine/CLI/Python API and artifact schema 1.7 remain preserved.

- [한국어 사용자 가이드](docs/desktop/USER_GUIDE.ko.md) · [English guide](docs/desktop/USER_GUIDE.en.md)
- [Windows packages and native validation](https://github.com/Koreapanda4444/DataParadox/actions/workflows/desktop-windows.yml) — choose a successful run and its package/evidence artifacts.
- [Support / actual validation scope](docs/desktop/SUPPORT_MATRIX.md) · [Release notes](docs/desktop/RELEASE_NOTES.md) · [Dependency notices](docs/desktop/THIRD_PARTY_NOTICES.md)
- Run from source: `python -m pip install -e '.[desktop]'` then `dataparadox-desktop`.


**표 데이터의 통계적 결론이 어떤 분석 조건에서 유지되거나 뒤집히는지 설명하는 로컬 분석 엔진입니다.**

CSV/Parquet와 확인된 지표·주장을 입력하면 기준 결론부터 검사하고, 허용된 분할·단일 범주 제외의 역전 사례,
최소 비용·기여량·근접 사례·탐색 범위를 JSON과 오프라인 보고서로 제공합니다. 인과관계는 자동 확증하지 않습니다.

- 엔진 `0.1.0`, Python `3.12+`.
- 개발 기준: [v1.8 기획서](docs/SPECIFICATION_v1.8.md). 실행 산출물 스키마: `1.7`.
- [전체 7단계·커밋 로드맵](docs/DEVELOPMENT_ROADMAP.md), [단계별 구현·검증 상태](docs/IMPLEMENTATION_STATUS.md), [실행 기록](docs/PROGRESS.md).
- 서버나 계정이 필요하지 않으며 입력 데이터는 자동 업로드하지 않습니다.

## 설치

```bash
python -m pip install .
dataparadox --help
```

개발 검사:

```bash
python -m pip install -e '.[dev]'
python -m pytest -q
python -m build
```

기록된 환경을 재구성하려면 `requirements-tested.txt`를 참고하십시오. 이는 검증에 사용한 Linux/Python 3.12 의존성 버전이며 모든 플랫폼의 고정 환경 보증이 아닙니다.

## 첫 audit와 실제 재현

```bash
dataparadox profile examples/simpson.csv
dataparadox audit examples/simpson.csv --metric examples/metric.yaml --claim examples/claim.yaml --output audit.json
dataparadox reproduce audit.json --data examples/simpson.csv
dataparadox bundle audit.json --output replay.zip --external-index
dataparadox bundle-reproduce replay.zip --data examples/simpson.csv
```

예제의 전체 차이는 `43/240 ≈ +17.92%p`, 두 난이도의 조건부 차이는 각각 `−5%p`입니다.
대칭 분해는 집단 내 기여 `−5%p`와 구성비 기여 `+22.92%p`로 합계가 일치합니다.
단일 범주 제외의 비용은 `35%`, `65%`입니다. 최소성은 선언한 단일 범주 제외 공간 안에서만 보증합니다.

`claim_m010.yaml`은 `stratify`만 허용하고 반대 임계값을 `10%p`로 둡니다.
같은 D01 수학적 역전은 유지되지만 Claim Witness는 0개, 두 범주의 Near-Miss 거리는 각각 `5%p`입니다.
정확히 `m=0.05`이면 Witness 0개/거리 0의 엄격 경계입니다.

[실제 생성 JSON](examples/results/audit.json), [오프라인 HTML](examples/results/audit.html), [Markdown](examples/results/audit.md),
[10%p 임계 결과](examples/results/audit_m010.json), [재현 확인](examples/results/replay_verification.json)을 제공합니다.
이 예제는 공개된 합성 데이터입니다. 개인 데이터로 만든 `local_full` 파일은 별도의 비공개 분석 자료입니다.

## Python API

```python
from dataparadox import audit, scan, ScanConfig, MetricSpec, ClaimSpec
from dataparadox.configuration import load_config

result = audit("examples/simpson.csv",
               load_config("examples/metric.yaml"),
               load_config("examples/claim.yaml"))
result.export_json("audit.json")
result.export_html("audit.html")

exploratory = scan("examples/simpson.csv", ScanConfig(
    metrics=[MetricSpec.model_validate(load_config("examples/metric.yaml"))],
    split_columns=["difficulty"],
))
exploratory.export_json("scan.json")
```

`scan`은 별도 `ScanArtifact` 프로파일이며 사전 등록된 주장의 독립 검증 지위를 만들지 않습니다.
지표를 지정하지 않으면 중립적인 0/1 값 비율만 안전 규칙으로 제안·평가합니다.
열 이름만 보고 성공 라벨·분모·노출량·가중치·독립성을 확정하지 않습니다.

## 지표 의미와 분석 자격

| 지표 | 개별 자료 | 집계 자료 | 주의 |
| --- | --- | --- | --- |
| 이항 비율 | 명시 결과·양성/음성 라벨 | 정수 분자·분모 | 임의정밀도 정수 누적·정확 유리수 비교 |
| 산술평균 | 수치값 | 합계·유효 개수 | 평균들의 단순 평균으로 대체하지 않음. 분산 정보 없으면 추론 보류 |
| 사건/노출률 | 사건 수·노출량 | 사건 합계·노출 합계 | 노출 단위/기간 확인. 초기 Witness 비용·최소성은 명시 보류 |

`dataparadox setup INPUT --out proposal.yaml`은 의미 확인이 필요한 제안을 출력합니다.
완전한 지표 설정을 명시적으로 확인하려면 `--metric metric.yaml --confirm-semantics`를 사용합니다.
`--interactive`는 실제 TTY에서만 질문합니다. 파일 파싱에 임의 Python/SQL/셸 표현식을 사용하지 않습니다.

등록 기준·후보 참조·변환 모집단은 서로 구분합니다. split 결측 제외로 모집단이 달라졌다면
같은 방향·같은 행 수라도 등록 주장에 대한 직접 Witness를 만들지 않습니다.

## 분석 유형

| ID | 제공 내용 | 실행 경로 |
| --- | --- | --- |
| D01 | 동일 프레임의 strict/partial 비율 역전, 별도 평균 역전 | `audit`, `scan` |
| D02 | 방향 이질성·효과 크기 변동 | `audit`, `scan` |
| D03 | pooled/비가중 범주평균/명시 표준화 비교 | `audit`, Python `ScanPolicy.standardization_reference_weights` |
| D04 | 평균/중앙값·entity/cluster 단위 제외 영향 진단 | 평균 `audit`, `dataparadox.influence` |
| D05 | 명시 기간창의 결론 민감도 | `time-compare` |
| D06 | day/week/month 집계·다른 기간 평균 estimand | `grain-compare` |
| D07 | 계열별 부호 안정성·명시 순위 시나리오 | `audit`, `dataparadox.robustness` |
| D08 | 후보 회계·검정 family·확인 제한 | 공통 계층, `dataparadox.validation` |
| D09 | 명시 선형 추세 제거 전후 상관 | `trend` |
| D10 | 명시 complete-case/선택 필터 민감도 | `missingness` |
| D11 | 작은 이항 셀·극단 비율·적격한 구간 추정 | `small-sample` |
| D12 | 확인된 사건의 기준율·조건부 확률 | `conditional` |
| D13 | 외부 모집단 부재/생존·선택 해석 위험 | 모든 분석의 경고 |
| D14 | 집계→개인 및 인과적 비약 위험 | 모든 분석의 경고 |

각 전용 명령의 `--help`와 [전용 계약·검증 안내](docs/USAGE_AND_LIMITS.md)를 참고하십시오.
D08은 별도 역설 발견을 부풀리는 탐지기가 아니며, D13/D14도 편향·인과를 자동 확증하는 탐지기가 아닙니다.

## 탐색·보고·검증

- 초기 audit 공간은 단일 분할 열 또는 전체 범주 정확히 하나의 제외입니다.
- Witness·Near-Miss·Frontier는 같은 평가 결과를 참조하며 후보 수를 증가시키지 않습니다.
- 계열별 Pareto 축은 비용 감소·잔여 지원 증가·반대 효과 증가입니다. 다른 비용 단위를 합치지 않습니다.
- 미시작·빈 공간·무자격·부분 미발견·전공간 유효 미역전을 별도 상태로 표시합니다.
- 미열거 후보 수는 증명하지 못하면 `null/count_unknown`입니다. 오류·보류·누락이 있으면 최소성·부재를 보증하지 않습니다.
- Wilson/Newcombe 또는 Welch 구간은 설계 조건을 충족할 때만 계산합니다. 군집·시간·설계 가중 추론은 전문 설계가 없으면 보류합니다.
- 사전 정의된 test family의 BH/Holm은 탐색적 보정이며 선택 편향·인과를 해결하지 않습니다.
- Holdout은 [지속 원장 API](docs/USAGE_AND_LIMITS.md)를 통해 최초 독립 baseline 주장만 확인할 수 있습니다. 재등록·재사용·이력 손실은 새 기회가 아닙니다.

HTML/Markdown은 JSON의 표시 계층입니다. 원본 행·원래 범주 라벨은 기본 생략하며 희소 셀과 연결 수치표를 함께 억제합니다.
공유가 필요하면 `share` 명령과 명시적 공개 정책을 사용하십시오. 미확인 문맥·희소/차분 위험은 파일 생성 전에 차단합니다.
공유 파생물은 수치·AST·지문·경로·원래 ID를 제거하며 `redacted_nonreplayable`입니다.

## 측정된 성능과 한계

합성 이항 집계표, 후보 3개, 원격 서버 없는 단일 로컬 실행에서 측정했습니다.

| 물리 행 수 | 캐시 사용 시간 | 피크 RSS |
| ---: | ---: | ---: |
| 100,000 | 2.277초 | 151.89 MiB |
| 1,000,000 | 20.707초 | 245.11 MiB |

[원시 실측과 환경](benchmarks/scaling_2026-12-24.json), [검증 범위](benchmarks/README.md).
200개 독립 유리수 기준표에서 잘못된 strict 판정/분류 오류는 0건이었습니다.
이는 해당 기준표와 워크로드의 결과이며 모든 데이터의 오탐 0·처리시간·RSS 보증이 아닙니다.

입력은 동일 바이트 스냅샷으로 읽으므로 원본 파일 크기와 파싱 중간 메모리가 필요합니다.
캐시 예산과 dataframe 소프트 게이트는 전체 프로세스 RSS 상한이 아닙니다. 시간/취소 검사는 협력적입니다.
기본 범주 8개·후보 1,000개·60초·분모 30 경고는 조정 가능한 출발 정책입니다.

Audit Diff, 고급 의미 동등성 가지치기, 여러 범주 동시 제외, 새 audit 관계, 대형 GUI/서버/클라우드는 현재 구현 범위에 포함하지 않습니다.
경쟁 도구 직접 실행은 `not_benchmarked`이며 독점·세계 최초·우월성을 주장하지 않습니다. 공개 패키지명 중복 조사와 PyPI 배포는 수행하지 않았습니다.
