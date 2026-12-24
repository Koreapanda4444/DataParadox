# DataParadox v1.8 확정 개발 로드맵

기준일: 2026-12-24 (Asia/Seoul). 대상: `Koreapanda4444/DataParadox`, 기본 브랜치 `main`.
첨부 v1.8 전체 2,999행을 최종 기능·검증 기준으로 사용한다. 현재 원격은 초기 커밋·브랜치·CI가 없는 빈 저장소다.
이 문서의 작업 정의와 실제 완료 증거는 구별한다. 구현 상태는 `docs/PROGRESS.md`에 기록한다.

## 1. 범위 및 우선순위

규범: v1.8 보완 > v1.7 우선 > v1.6 > v1.5 > v1.4 > 이전 이력.
문서 버전은 1.8, 실행 산출물·후보 우주·정규화·번들 버전은 1.7이다.
원문은 `docs/SPECIFICATION_v1.8.md`에 바이트 그대로 보존한다.

목표는 CSV/Parquet의 확인된 지표와 주장을 로컬에서 분석하여 기준 성립, 허용 변환의 역전·근접 사례,
계열별 최소 비용·기여량·탐색 범위·통계적 제한·재현을 제공하는 Python 3.12+ 엔진이다.
CLI, Python API, JSON/정적 HTML/Markdown, 로컬 재현 번들이 산출물이다.
Polars를 표 처리·분할·공유 집계에 사용하되 정수 count의 고정폭 overflow 전에 Python 임의정밀도 누적을 사용한다.
모델은 Pydantic으로 통일하고 CLI는 Typer/Rich를 사용한다. 통계는 SciPy의 검증된 구현을 사용한다.
원본은 읽기 전용이며 원격 전송·자동 게시하지 않는다.

### 누락·충돌 검토 및 확정 처리

| 쟁점 | 적용할 최종 처리 | 기준 |
|---|---|---|
| D01 strict와 Claim-flip의 임계값 충돌 | D01은 정확한 부호만 사용, Witness는 엄격한 반대 `minimum_effect`를 독립 적용 | §4.4.1, §9.6.2, §13.5 |
| 같은 방향/행 수를 같은 모집단으로 오인 | 실제 원본 행 식별 집합·지원량 검증, 세 프레임 기록. changed/indeterminate이면 등록 Witness 금지 | §3.7.2 |
| 미실행 후보 ID에 실행 결과 지문 요구 | 계획 규칙으로 선행 ID 생성, 미해석 프레임은 null | §6.1.2 |
| 후보 수와 Finding/Evidence/Witness 수 혼합 | 고유 후보의 종료 상태 1개 및 네 회계 등식. 객체 수는 별도 계산 | §6.4 |
| Finding이 있으면 Claim-flip 미발견 불허 | Witness 수+완전성으로 판단. strict Finding 1/Witness 0 허용 | §6.3.4 |
| 구버전 JSON/YAML과 스키마 충돌 | 역사적 예시를 신규 출력에 사용하지 않고 1.7 core schema+의미 검증 적용 | §9.6.1~4 |
| 내장/외부 후보 인덱스 중복 | embedded XOR external, external일 때 candidates 키 자체 생략 | §9.7.1 |
| 문서상 자산 제공과 실제 파일 부재 | CSV/schema/m0 생성, m010 별도 구성. 독립 수학·스키마·참조·회계 검사와 엔진 재실행 분리 | §18.6 v1.8 |
| Golden m0의 Frontier 미실행 | 정적 문서 fixture는 그대로 유지. 런타임은 실제 실행한 대표 Frontier를 별도로 검증 | §9.6.3, §12 |
| 후보 우주 예시에 남은 1.6 | 현재 정본 버전은 1.7. 의미 규칙은 계승 | §0, §9.6.1 |
| 미시작/빈 공간/무자격/부분/완전 미역전 | 각각 독립 상태. 부분/오류/보류는 부재·최소성 증명 금지 | §6.3.4, §6.4.2 |
| audit core schema를 scan에 재사용 | 별도 ScanArtifact 1.7 프로파일을 정의하고 Claim/holdout 확인 지위 자동 생성 금지 | §9.6.1 |
| 초기 audit 관계와 후기 순위/시간 분석 | audit A_gt_B/A_lt_B 유지. 후기 전용 기술분석 계약을 분리, 미정 관계 추측 금지 | §3.6, §12.6 |
| holdout 새 등록/파일명 변경으로 독립성 회복 | 지속 원장·계보·설계·프로토콜과 모든 사용 이력으로 fail closed | §7.7.1 |
| 로컬 정본을 안전한 공유본으로 오인 | 별도 공개 프로파일. 위험 미확정은 차단. 공유 파생물은 비재현 상태 | §9.7.2, §14.1 |
| 14개 ID를 모두 자동 확증 탐지기로 해석 | D08은 공통 계층, D13/14는 경고. D09~12는 명시 계약을 갖춘 조건부 분석 | §4, §12 |
| P2 후속을 필수로 승격 | Audit Diff·고급 동등성 가지치기·GUI는 후속 유지, 현재는 대응 메타데이터/설계만 | §12.1, §18.2 |
| 경쟁 도구의 예전 소개를 현재 우위 증거로 사용 | 직접 실행하지 않은 비교는 not_benchmarked, 우월/독점 주장 금지 | §15.2 |

### 기능 전수 배치

| 기능/ID | 최초 구현 | 완결/확장 시점 | 핵심 검증 |
|---|---|---|---|
| CSV/Parquet·원본 바이트 지문·기술 프로파일 | S1/C04 | S7/C35 | 실제 읽은 바이트, 타입·결측·파싱 옵션·원본 불변 |
| MetricSpec/ClaimSpec·등록/의미 지문·임계값 | S1/C03 | S3/C13 | kind별 필수 입력, strict decimal 경계, 미성립 선행 종료 |
| 안전 필터·삼중 PopulationFrame | S1/C05 | S3/C13 | 임의 코드 금지, 행 집합·제외량·모집단 진리표 |
| Guided Setup | S1/C06 | S6/C29 | 제안/확인 분리, non-TTY 자동 승인 0 |
| Capability Matrix·Partition Diagnostics | S1/C07 | 각 지표 추가 시 갱신 | 계산/방향/추론 지원 분리, 영분모·누수·결측 |
| D01 비율 strict/partial | S2/C08~09 | S3/C16 | 정확 유리수, 무역전·동률·결측 가짜 strict 0 |
| Flip Explanation/Drilldown | S2/C09 | S5/C24 | within=-1/20, composition=11/48, total=43/240 |
| Candidate Universe·계획 ID·종료 상태 | S1/C03 | S3/C11~12 | 선행 ID, 유일성, 상태 전이, 미열거 count_unknown |
| Minimal Witness | S3/C13 | S4/C20 | 단일 열/한 범주 제외만, 비용 35%/65%, 완전성별 최소성 |
| Near-Miss | S3/C14 | S6/C27~28 | 반대 임계 거리·경계 0, 프레임 변경 제외, evaluated 범위 |
| Frontier | S3/C14 | S4/C20 | 계열별 top-k→Pareto, 비용 단위·지원량·완전성 분리 |
| Manifest/Attestation·D08 | S3/C12 | S4/C19 | 네 등식, 재시도 횟수, 미시작/빈/부분/부재 상태 |
| JSON core schema·Golden·교차 검증 | S2/C10 | S3/C15 | 문서/엔진 독립 증거, refs/count/math/frame 실패 차단 |
| HTML Summary·재현 명령 | S3/C16 | S5/C24~25 | JSON 값/상태와 동일, 원본 행·희소 셀 기본 억제 |
| D02 이질성 | S4/C17 | S4 | 독립 합성 사례, 동일 앵커 복수 근거/단일 카드 |
| D03 분모/표준화·count_rate | S4/C18 | S5/C21 | pooled/평균/명시 기준 가중치, estimand 변경 |
| D07 Robustness Envelope | S4/C19 | S6 | 사전 시나리오 family별 유지/반대/불명·효과 범위 |
| D04 평균·강건/영향 진단 | S5/C21 | S5 | individual/aggregate mean, entity/cluster 단위 LOO, 삭제 0 |
| 통계 구간·다중검정·검증 분기 | S5/C22 | S5 | Wilson/적합한 차이 구간, BH/Holm family, 종속 설계 보류 |
| Holdout Usage Ledger | S3 탐색 상태 | S5/C23 | 영속·원자 쓰기·동시성·손상·재등록·재사용·계보 미상 차단 |
| Reproduction Bundle | S3 JSON/명령 | S5/C25 | embedded/external XOR, 경로·checksum·refs·재계산 상태 |
| 로컬/공유 출력 구분·노출 게이트 | S3 비공개 | S5/C26 | 원본/희소/차분/라벨/AST/경로/지문 제거 또는 차단 |
| D05 기간 선택 | S6/C27 | S6 | 사전 승인 기간·단위·지원량·종속 경고·경로 재현 |
| D06 집계 단위 | S6/C28 | S6 | 분자/분모 보존, 단위·estimand 변경·후기 비용 범위 |
| scan·집중분석·Python API | S6/C29 | S7 | 공통 계산 엔진, 별도 scan schema, audit 검증으로 위장 0 |
| D09 추세 가상 상관 | S7/C30 | 조건부 기술분석 | 추세 전후 상관, 시간 계약·인과 미확증 |
| D10 누락·선택 민감도 | S1 품질 경고 | S7/C31 | 명시 정책별 프레임·효과·제외량, 누락 표본 복원 주장 금지 |
| D11 소표본 극단성·D12 조건부 확률 | S1 경고 | S7/C32 | 구간/지원량, 사건·분모 확인, 조건 방향 구분 |
| D13 생존자·D14 생태학/인과 경고 | S1 의미 경고 | S7/C33 | 외부 모집단 없으면 미확인, 집계에서 개인/인과 단정 금지 |
| 공통 캐시·자원 제어·실측 | S3 예산 | S7/C34~35 | 다른 계약 캐시 분리, 취소/상한 스냅샷, 100k/1m 시간·RSS |
| Audit Diff | 후속 설계 | 단계7 이후 별도 결정 | 대응 키·비교 가능성·coverage 변경 설계만 |
| Redundancy-aware Search | S3 정규화·S7 캐시 | 고급 증명/실측 후 별도 | 값 유사성으로 의미 후보 제거 금지 |
| 선택 UI/다중 범주 제외/새 audit 관계 | 후속 | 명시 계약·별도 결정 전 미지원 | 현재 필수 완료/지원으로 표시 금지 |

## 2. 순차 커밋 로드맵

각 행은 하나의 기능 단위 커밋이다. 직전 행의 검증과 원격 반영 확인 후 다음 행을 진행한다.
공유 기반을 사용하는 후속 기능도 테스트·명세·변경을 해당 기능 커밋에 함께 둔다.
실제 오류 수정이 필요하면 `Cxx-fix`를 바로 뒤에 추가 기록하고 동일하게 한 커밋 한 푸시한다.
여러 기능을 한꺼번에 생성한 뒤 커밋만 나누지 않는다.

| 번호 | 단계 | 커밋 제목/실제 작업 | 통과해야 할 검증 |
|---|---|---|---|
| C01 | 사전 | docs: lock v1.8 scope and seven-stage commit roadmap | 전체 기능·규범 충돌·후속 경계 대응 확인 |
| C02 | S1 | build: bootstrap Python package and CI with pinned specification | 패키지 설치, CLI help, 원문 SHA-256 일치, CI 명령 재현 |
| C03 | S1 | feat: define semantic contracts and canonical planning identities | kind/grain 필수 필드·등록 독립 지문·decimal 임계·선행 ID |
| C04 | S1 | feat: load fingerprinted CSV and Parquet with technical profiles | 유효/무효·null·중복·큰 정수, 바이트 파싱 동일성·원본 불변 |
| C05 | S1 | feat: evaluate safe filters and explicit population frames | AST 잘못된 연산/코드 거부, 실제 행 동일성·누락 지원량 |
| C06 | S1 | feat: add guided metric proposals and confirmed setup | non-TTY needs_confirmation, YAML safe load, 명시 확인만 확정 |
| C07 | S1 | feat: gate metric capabilities and partition eligibility | 분모/가중/관측 단위·ID·결과파생·미래·양측 지원·결측 |
| C08 | S2 | feat: aggregate exact rates with overflow-safe arithmetic | arbitrary ints, null-only/0/0/양수/0/NaN/Inf, Fraction oracle |
| C09 | S2 | feat: detect D01 reversals and decompose observed gaps | §8·partial·tie·negative baseline·프레임 반례·분해 합계 |
| C10 | S2 | test: materialize independent v1.7 golden validation assets | 4개 자산 실재, schema 동일, m0/m010 schema·수학·참조·회계 |
| C11 | S3 | feat: plan deterministic authorized candidate universes | 단일 열·전체 한 범주·중복·순서·미실행/부적격 ID·깊이 제한 |
| C12 | S3 | feat: track search lifecycle and coverage accounting | 모든 종료/재시도/부분열거·네 등식·상태 조합·원자 스냅샷 |
| C13 | S3 | feat: audit claims with frame-safe minimal witnesses | V15-C/P/W·V17-F, m0/.05/.10, 35%/65%, 기준 미성립 스킵 |
| C14 | S3 | feat: derive near misses and representative flip frontiers | 경계거리·역전 제외·동률 순서·계열별 최소성·부분범위 |
| C15 | S3 | feat: validate canonical artifacts and reference integrity | schema 누락/중복 ID/교차 참조/거짓 최소성·부재/정밀도 오류 거부 |
| C16 | S3 | feat: deliver audit CLI summary reports and verified replay | §18.1/18.6 전부, JSON/HTML 일치·XSS escape·replay matched/differed/blocked |
| C17 | S4 | feat: link D02 heterogeneity evidence to analysis anchors | 방향 이질성 독립 사례, D01/D02 중복 카드 0, 다른 frame 별도 |
| C18 | S4 | feat: compare D03 pooled and standardized estimands | 명시 비음수 합1 가중치·분모·노출 단위·estimand 변경 |
| C19 | S4 | feat: summarize D07 robustness and D08 validation scope | 사전 family 시나리오 수·부호·불명·post_hoc, 확률/인과 과장 0 |
| C20 | S4 | feat: compute family-specific Pareto flip frontiers | dominance oracle·비교불가 계열 분리·partial 완전성 |
| C21 | S5 | feat: add D04 influence and aggregated mean contracts | mean/median·cluster LOO·분산 없는 집계 보류·원본 불변 |
| C22 | S5 | feat: add design-aware intervals and multiple-testing validation | 독립/종속/설계 가중 분기·Wilson/차이 구간·BH/Holm 기준값 |
| C23 | S5 | feat: persist holdout usage with fail-closed confirmation gates | 원자 쓰기/락·손상·원장 손실·재등록·조회·선택·계보/독립성 미상 |
| C24 | S5 | feat: render accessible detailed HTML and Markdown reports | 정본 동일·7개 정보 구역·표 텍스트·원본/희소셀/차분 기본 억제 |
| C25 | S5 | feat: package atomic reproducible bundles and external indexes | XOR·경로탈출/심링크·missing/tamper/count/refs·실제 replay |
| C26 | S5 | feat: gate redacted sharing across all export formats | 희소·차분·AST/라벨/경로/지문·public ID·비재현·정본 보존 |
| C27 | S6 | feat: audit declared D05 time windows | 기간·단위·최소 지원·승인 범위·종속 보류·재현 |
| C28 | S6 | feat: compare D06 aggregation grains | 재집계 분모 보존·동일/다른 estimand·비지원 비용 보류 |
| C29 | S6 | feat: expose scan profiles and public Python APIs | CLI/API 동일 수치·scan schema·안전 자동모드·명시 집중 분석 |
| C30 | S7 | feat: diagnose D09 trend-induced correlation | 합성 추세/무추세·추세 제거 전후·시간/정렬 조건·비인과 |
| C31 | S7 | feat: compare D10 declared missingness policies | complete-case/명시 정책·프레임 변화·unknown missingness 원인 |
| C32 | S7 | feat: explain D11 small samples and D12 conditional rates | Wilson·희소 경고·Bayes 분모 정합·정의 없는 경우 보류 |
| C33 | S7 | feat: unify D13 and D14 interpretation warnings | 외부 모집단 미상/집계 개인 해석·인과 미확증 전 출력 일관 |
| C34 | S7 | perf: share bounded aggregate caches with safe cancellation | 캐시 on/off 동일·다른 contract 격리·budget/cancel·메모리 상한 표시 |
| C35 | S7 | perf: measure scaling and planner losses on controlled workloads | 100k/1m 시간/RSS/환경/캐시 효과·oracle 오탐·Planner missed 별도 |
| C36 | S7 | docs: publish tested capabilities examples and final acceptance evidence | 전체 회귀·배포물 설치·사용 예제·미지원/미검증·성능 실제값·경쟁 not_benchmarked |

## 3. 단계별 종료 게이트

S1(C02~07): 세 kind의 입력 계약, CLI profile/setup, 지문/안전 필터/프레임/지원 매트릭스가 동작하고
의미 미확인을 자동 승인하지 않는다. 계수 오류·기준 미성립은 명시 상태다.

S2(C08~10): §8 전체 57/80 대 64/120, 범주 각각 -1/20, 분해 -1/20+11/48=43/240을 독립 검산한다.
큰 정수·null-only·영분모·tie·분할 결측에서 거짓 strict 0이다. 문서 Golden과 런타임 증거를 구분한다.

S3(C11~16): §18.1의 12개, §18.1.1의 6개, §18.6(A~E)를 전부 검사한다.
m0: Finding1/Witness2, m.05: Finding1/Witness0/거리0, m.10: Finding1/Witness0/거리.05.
모집단 진리표·후보1/Witness2·네 회계식·미시작/빈공간/무자격/부분/완전 부재·schema/refs·재실행을 검사한다.
한 항목이라도 실패하면 S3 완료를 선언하지 않는다.

S4(C17~20): D01 외 독립 사례·같은 앵커의 여러 Evidence·서로 다른 모집단의 related 링크,
계열별 Robustness/Pareto가 실제로 동작한다. 수학적 관측과 추론은 독립이다.

S5(C21~26): D04/집계 평균·추론 지원 조건·지속 원장·상세 보고·정식 번들이 동작한다.
외부 인덱스 XOR·안전 경로·checksum/refs/회계·진짜 replay와 공유 노출/차분 게이트를 검사한다.
검증 불충분 시 not_validated/blocked_missing_design/blocked_policy를 유지한다.

S6(C27~29): 승인 기간/집계 계약과 공통 CLI/API, scan 별도 프로파일을 제공한다.
새 변환에서 아직 정의되지 않은 minimality/Near-Miss/Frontier를 초기 audit 보증에 편입하지 않는다.

S7(C30~36): D09~12의 조건부 계약과 D13/14 경고, 실측 캐시/자원/성능/정확성 보고를 완성한다.
100k/1m 측정을 못했거나 재현/오탐 문제가 남으면 미완료를 기록한다.
선택 UI, Audit Diff 및 고급 동등성 가지치기는 도입 근거 전까지 후속 설계로 유지한다.

## 4. 검증·기록·푸시 규칙

- 기능을 구현한 즉시 관련 수학/경계/상태 테스트를 실행한다. 단계 종료에는 누적 회귀와 CLI 실행을 수행한다.
- 정적 설계 fixture 검증과 Polars 엔진 실행 검증은 서로 다른 테스트·증거로 남긴다.
- 무작위 소규모 정수표는 독립 Fraction oracle과 대조하고 오탐과 Planner 미탐색을 별도 집계한다.
- HTML/Markdown은 JSON의 표시 계층이다. 반올림 표시값으로 재판정하지 않는다.
- 각 커밋은 테스트 통과 후 원격 main에 정확히 한 번 반영하고 head SHA를 확인한다. 실패 시 다음 커밋을 쌓지 않는다.
- Git CLI 인증이 없다면 연결된 GitHub Git Data API로 트리→커밋→expected head 검증을 거친 1회 ref 갱신을 사용한다.
  이는 커밋 하나를 원격에 반영하는 동일한 단위이며 일괄 묶음 푸시·force push는 하지 않는다.
- 실행 증거는 PROGRESS에 커밋 번호·검증 명령/결과·한계로 기록한다. 계획/구현/실행/실측/보호 검증을 구분한다.
- CI 사용 권한이 제한되면 로컬 동일 검사를 수행하고 원격 CI 미실행을 표시한다. 실패를 숨기거나 기능을 자동 축소하지 않는다.
- 경쟁 제품 직접 실행 환경이 없으면 not_benchmarked를 유지한다. 이름 중복 조사·서명 배포·공개 릴리스는 개발 완료와 별도다.
