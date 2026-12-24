# 전용 계약·검증 안내

모든 전용 진단도 로컬 원본을 보존하고 지문·설정·제외량·해석 제한을 기록한다.
전용 프로파일은 audit core schema의 사전 Claim/Witness/최소성 보증을 자동 상속하지 않는다.

## 출력과 재현

`audit --output`은 `.json`, `.html`, `.md`를 지원한다. 실제 재현에는 JSON과 동일 원본이 필요하다.
`reproduce`는 audit, scan, 시간창, 집계, 추세, 결측, 소표본, 조건부 확률 프로파일을 재계산한다.
`matched`는 실제 재실행 일치, `differed`는 값/범위/환경 차이, `blocked`는 원본·버전·무결성 등 조건 부재다.
정적 검사는 `not_run`이며 문서 Golden을 재현 성공으로 바꾸지 않는다.

압축 번들은 `run_artifact.json`, metric/claim/resolved config/environment, `replay.md`, `checksums.json`을 담는다.
외부 인덱스일 때만 `indexes/candidates.jsonl`을 만들고 정본의 `candidates` 키를 생략한다.
해시·건수·참조·회계·중복 설정·경로를 검산하며 기본으로 원본 데이터는 포함하지 않는다.

## D05·D06 시간 계약

```yaml
time_column: timestamp
input_timezone: Asia/Seoul
baseline_start: '2026-01-01'
baseline_end_exclusive: '2026-04-01'
minimum_window_days: 7
minimum_support: '30'
missing_time_policy: defer
windows:
  - window_id: february
    start: '2026-02-01'
    end_exclusive: '2026-03-01'
```

```bash
dataparadox time-compare data.csv --metric metric.yaml --time-spec time.yaml --output windows.json
dataparadox grain-compare data.csv --metric metric.yaml --time-spec time.yaml --frequencies day,week,month --output grains.json
```

기간은 baseline 안에 있어야 하며 끝은 배타적이다. naive 시간에는 명시 시간대를 적용한다.
D06은 pooled 분자/분모 보존을 검산한다. equal-period 평균은 다른 estimand로 표시한다.
시간·노출량의 Witness/Near-Miss/Frontier 비용 계약은 아직 지원하지 않으며 결과에 이유를 남긴다.

## D09~D12의 조건부 진단

- `TrendSpec`: 명시 time/x/y 열·시간대·최소 관측·정규 시간 간격. 선형 추세 전후 상관을 비교한다. 계절성/임의 시계열 모형 탐색을 자동 수행하지 않는다.
- `MissingnessSpec`: `scenarios: [{scenario_id, complete_case_columns, filters}]`. 선언된 관측 모집단의 차이만 평가한다. 미관측 자료를 복원하거나 MCAR/MAR/MNAR를 확정하지 않는다.
- D11: `small-sample INPUT --metric metric.yaml --split COLUMN --output cells.json`. 이항 시행 지원량·극단 비율·경고와, 독립성 확인 시 구간을 제공한다.
- `ConditionalProbabilitySpec`: 두 사건의 열·양성/음성 라벨·사건 정의·관측 단위·선택적 공동 count 열·`semantics_confirmed`가 필요하다. 조건별 분모가 0이면 계산 불능이다.

이 모델은 `dataparadox.diagnostics`에 공개한다. JSON/YAML 키는 같은 이름을 사용한다. 임의 수식·실행 코드는 받지 않는다.

## 통계 구간과 복수 탐색

`dataparadox.validation.comparison_uncertainty(frame, metric)`은 독립성이 확인된 이항 또는 평균 자료만 지원한다.
집계 평균의 추론에는 `sum_of_squares` 등 분산 정보가 필요하다.
설계 가중치·군집·반복·시간 의존 자료의 전문 추론과 bootstrap은 현재 보류한다. 기술 계산과 추론 지원을 구분한다.

`adjust_test_family(tests, declared_ids, method='holm'|'bh', predeclared=True)`는 사전 정의된 전체 test family를 요구한다.
보정 결과는 `exploratory_adjusted`이며 독립 확인/인과로 승격하지 않는다.

## 지속 holdout 원장

`dataparadox.holdout`의 `initialize_ledger`, `HoldoutUsageLedger`, `HoldoutProtocol`,
`register_holdout_protocol`, `confirm_baseline_on_holdout`을 사용한다.

1. 분리 설계·데이터 계보·독립성을 외부에서 확인한다. 바이트 SHA나 다른 파일명만으로 독립성이 생기지 않는다.
2. 원장을 초기화하고 반환한 `ledger_id`를 별도로 보관하여 이후 같은 정체성을 요구한다.
3. 원본 실행/holdout 지문·분할 설계·고정 주장·확인 방법·등록 시각을 프로토콜로 고정하고 원장에 사전 등록한다.
4. 처음으로만 실제 holdout 이항 Newcombe 구간을 계산한다. 방향 임계값을 통과하면 `registered_baseline_claim_only` 범위로 확인한다.
5. 열람·선택·확인 후 같은 partition/holdout을 다시 사용하거나, 이력이 없거나 손상되면 확인 지위를 부여하지 않는다.

현재 확인 방법은 독립 이항 baseline 주장에 한정한다. 사후 선택한 split/제외 Witness나 인과에 확인을 전파하지 않는다.
원장은 단일 작성자 락·원자 교체·fsync·sequence/checksum 사슬을 사용하지만 악의적인 원장 전체 교체를 인증할 수는 없다.

## 공유 정책

```json
{
  "explicit_export_request": true,
  "disclosure_context_confirmed": true,
  "data_classification": "reviewed_aggregate",
  "minimum_group_support": 30,
  "allow_derived_statuses": true
}
```

```bash
dataparadox share audit.json --policy share-policy.json --output shared.json
```

현재 공개 파생물은 수치/라벨/지문/경로/AST/원래 ID가 없는 요약이다. `.json/.html/.md/.zip`에 동일 정책을 적용한다.
희소 셀·필터 문맥·외부 공개 자료의 위험이 불명확하면 보류한다. 기준 30 자체가 보편적인 비식별 안전 증명은 아니다.
JSON 로컬 정본과 공개용 요약은 같은 재현 자산이 아니다. 공유 ID는 임의로 재매핑되며 재현 지위는 `redacted_nonreplayable`이다.

## 실측·후속 범위

기본 메모리 게이트는 dataframe 추정치에 관한 소프트 제한이다. 원본 바이트 스냅샷·파싱·Polars 메모리까지 강제로 제한하지 않는다.
Python 계산은 4,096행 간격으로 취소를 검사하며 native 연산 중 실시간 취소/하드 deadline을 보증하지 않는다.
미열거·보류·오류가 있으면 최소성·역전 부재 보증은 중단한다.

Audit Diff 대응 키는 기록하지만 비교 UI/엔진은 후속이다. 값이 같거나 상관이 높다는 이유만으로 다른 의미의 후보를 제거하지 않는다.
선택 UI·고급 파레토 시각화·여러 범주 동시 제외·서버/클라우드·대형 GUI는 추가하지 않았다.
