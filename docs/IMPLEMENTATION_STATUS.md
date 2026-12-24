# DataParadox v1.8 구현·검증 최종 상태

최종 엔진: **0.1.0**. 기준 문서 v1.8, 산출물·후보·번들 스키마 1.7.
기능별 계획·작업·검증의 원문 대응은 [확정 로드맵](DEVELOPMENT_ROADMAP.md)을 따른다.

## 단계 종료 증거

| 단계 | 구현·검증 결과 | 주요 증거 |
| --- | --- | --- |
| 1 | CSV/Parquet·의미 계약·안전 AST·프레임·setup·지원 매트릭스 | test_contracts/data/population/setup/eligibility |
| 2 | 정확 이항 집계·D01 strict/partial·대칭 분해·4개 정적 검증 자산 | test_arithmetic/d01/golden |
| 3 | audit·후보/Witness 분리·회계·부재 상태·Near-Miss·대표 Frontier·정본 교차 검사·실제 재현 | test_planner/manifest/audit/alternatives/artifact/delivery/acceptance_edges |
| 4 | D02/D03/D07·D08 문맥·같은 앵커 근거 연결·계열별 Pareto | test_multitype/alternatives |
| 5 | D04·집계 평균·설계별 구간/보정·지속 holdout 원장·상세 보고·외부 인덱스 번들·공유 보호 | test_means/validation/holdout/delivery/bundle/sharing |
| 6 | D05 기간창·D06 집계·공통 Python API·별도 scan 프로파일 | test_temporal/api/delivery |
| 7 | D09~D12 조건부 진단·D13/14 경고·bounded 캐시/취소·성능/누락 실측·설치형 패키지 | test_diagnostics/executor/benchmark_evidence/acceptance_edges, scripts/benchmark.py |

정적 Golden/schema 검증과 실제 엔진 실행은 별도 테스트다. 첫 데모 핵심 게이트의 결과:

| 게이트 | 실행 결과 |
| --- | --- |
| §8 산술·분해 | 57/80−64/120=43/240; within=−1/20; composition=11/48 |
| m=0 / .05 / .10 | D01 수학적 역전 유지; Claim Witness 2 / 0 / 0; Near-Miss 거리 0 / .05 |
| 세 모집단 프레임 | 실제 원본 행 집합으로 동일성 검사; changed/indeterminate의 등록 Witness 금지 |
| 단일 제외 | 비용 .35/.65, 정확히 하나의 전체 범주와 승인 매개변수/계획 ID 재검증 |
| 회계·탐색 상태 | 4개 회계식, 재시도 고유 후보/호출 횟수 분리, skipped/empty/ineligible/partial/full absence |
| JSON 정본 | Draft2020-12·참조/상태·지문·정확 수학/지원량·비용 검사, 구버전/변조 blocked |
| 재현 | 예제 audit, m010, 외부 JSONL 번들 실제 재실행 matched |
| 공유 | 명시 공개 정책 필요, 희소/차분·필터 문맥은 차단, 공개본은 비재현 요약 |
| 독립 oracle | 200개 표, 참 strict 5개, 가짜 strict 0개, 분류 오류 0개 |
| Planner 누락 | 완전 탐색 참 flip 후보3개 중 제한 탐색1개 실행/2개 미탐색을 별도 기록 |

## 빌드·실행 환경

- 로컬 Python 3.12 누적 pytest와 compileall 및 CLI 실행 검증.
- GitHub Actions Python 3.12/3.13에서 pytest·CLI help·wheel/sdist 빌드 확인.
- `python -m build`로 0.1.0 wheel/sdist 생성.
- 별도 venv에서 wheel 설치 위치·내장 schema·실제 audit/참조 검증 확인. 이 venv는 검증된 의존성을 system-site-packages로 재사용했다.
- 실제 생성된 합성 예제 및 재현 결과: `examples/results/`.

## 실측

캐시 사용 100k행: 2.277초/151.89MiB, 1m행: 20.707초/245.11MiB.
캐시 미사용: 각각 4.459초/145.96MiB, 48.148초/238.14MiB.
측정 HEAD·환경·수치·워크로드·한계는 `benchmarks/`에 보존했다. 한 구성당 1회 측정이며 보편적 성능 보증이 아니다.
경쟁 제품 실행은 **not_benchmarked**로 유지한다.

## 범위 결정·한계

- D09~D12는 명시 계약을 받는 조건부 진단이며 기본 audit가 임의로 활성화하지 않는다.
- D08은 공통 계층, D13/14는 해석 경고다. 14종을 모두 자동 확증 탐지기로 부풀리지 않는다.
- 집계 평균의 분산 부재, 종속/시간/설계 가중의 전문 추론은 보류한다.
- 정식 holdout 확인은 외부에서 계보·독립성이 확인되고 사전 원장 등록을 한 독립 이항 baseline 주장만 지원한다. 탐색 후 변환·인과에 전파하지 않는다.
- count_rate의 초기 Witness 비용, 시간/집계 전용 Near-Miss/Frontier/최소성 계약은 명시 미지원이다. 산술 비교는 제공한다.
- 선택 UI·Audit Diff·고급 동등성 가지치기·다중 범주 제외·새 Claim 관계는 원문에 따른 후속 상태다.
- 캐시 예산/소프트 메모리 게이트·협력적 취소는 전체 RSS/하드 deadline 보증이 아니다.
- PyPI 게시·GitHub 릴리스·제품명 독점성 확인·외부 서비스 배포는 수행하지 않았다.

## 커밋·원격 반영 기록

기능 커밋과 필요한 수정 커밋을 순서대로 생성하여 각각 한 번 원격 main에 반영했다.
커밋 병합·squash·force push·일괄 푸시는 하지 않았다. C07의 실패 검사 후 게시 절차 오류는 C07-fix와 PROGRESS에 공개 기록했고 이후 게시 함수에서 검사 실패를 차단했다.

| 작업 | 커밋 | 제목 |
| --- | --- | --- |
| C01 | [9c0d231](https://github.com/Koreapanda4444/DataParadox/commit/9c0d2312633957d3f8566ba0e8c0397c5809702f) | docs: lock v1.8 scope and seven-stage commit roadmap |
| C02 | [352e9d0](https://github.com/Koreapanda4444/DataParadox/commit/352e9d0f16d57437eea8f2549d17db038bb931a6) | build: bootstrap Python package and CI with pinned specification |
| C03 | [3549785](https://github.com/Koreapanda4444/DataParadox/commit/354978564599f10629651178cbb6912bfc7a71f8) | feat: define semantic contracts and canonical planning identities |
| C03-fix | [54e1dd0](https://github.com/Koreapanda4444/DataParadox/commit/54e1dd0cbdb77de64130d0c131d2dd39ac57bbe5) | fix: serialize exponent effect thresholds as canonical decimals |
| C04 | [cf75df3](https://github.com/Koreapanda4444/DataParadox/commit/cf75df37fd80357f9db738aa2efc2495c0bb95bb) | feat: load fingerprinted CSV and Parquet with technical profiles |
| C05 | [85fcd3d](https://github.com/Koreapanda4444/DataParadox/commit/85fcd3db8431c1dcde8805e00358d0d053a5bb43) | feat: evaluate safe filters and explicit population frames |
| C06 | [abb4edf](https://github.com/Koreapanda4444/DataParadox/commit/abb4edf3e41ec9bcb72ffe43179252dd9cb62876) | feat: add guided metric proposals and confirmed setup |
| C07 | [f11dd89](https://github.com/Koreapanda4444/DataParadox/commit/f11dd897594ef8453a89d46011adcd528d79363d) | feat: gate metric capabilities and partition eligibility |
| C07-fix | [6fa1ed0](https://github.com/Koreapanda4444/DataParadox/commit/6fa1ed05353e4e6717275ddf976414567d3ff286) | fix: reject comparison-column partitions before projection |
| C08 | [db2eafb](https://github.com/Koreapanda4444/DataParadox/commit/db2eafbcbd4199703e238219789a8b8c0b964b3d) | feat: aggregate exact rates with overflow-safe arithmetic |
| C09 | [c1e274d](https://github.com/Koreapanda4444/DataParadox/commit/c1e274d41e1616543cda8e36be134f7cae3d7ca7) | feat: detect D01 reversals and decompose observed gaps |
| C10 | [f18362b](https://github.com/Koreapanda4444/DataParadox/commit/f18362b0aa23ba744c33d43cddac9c5896138537) | test: materialize independent v1.7 golden validation assets |
| C11 | [b984690](https://github.com/Koreapanda4444/DataParadox/commit/b9846902272130d27df0102154ef29408abef8d3) | feat: plan deterministic authorized candidate universes |
| C12 | [4e2b648](https://github.com/Koreapanda4444/DataParadox/commit/4e2b6484ea2ffe0bd7683c22e777bf2ca1607721) | feat: track search lifecycle and coverage accounting |
| C13 | [c4ad3de](https://github.com/Koreapanda4444/DataParadox/commit/c4ad3de239374413e41008ec0a0f382e5665d0b8) | feat: audit claims with frame-safe minimal witnesses |
| C14 | [e8dafee](https://github.com/Koreapanda4444/DataParadox/commit/e8dafeefec6dc76b668a815e073161f4c6b4e35a) | feat: derive near misses and representative flip frontiers |
| C15 | [dfc59bd](https://github.com/Koreapanda4444/DataParadox/commit/dfc59bd0a50e3d7d62b41b1b54c17b44c6e9647e) | feat: validate canonical artifacts and reference integrity |
| C16 | [b706316](https://github.com/Koreapanda4444/DataParadox/commit/b7063166fbbafc6cad346f710a5175b2c7ab7e9e) | feat: deliver audit CLI summary reports and verified replay |
| C17 | [009390e](https://github.com/Koreapanda4444/DataParadox/commit/009390eea8aec7abfe1dc777f7f2f2ff56aefbcf) | feat: link D02 heterogeneity evidence to analysis anchors |
| C18 | [614d401](https://github.com/Koreapanda4444/DataParadox/commit/614d4012e036ee2686a408b931cf4fa30d726c03) | feat: compare D03 pooled and standardized estimands |
| C18-fix | [4c23e25](https://github.com/Koreapanda4444/DataParadox/commit/4c23e25f1a799c1cf6bfd1297cf512d6899e8e5c) | fix: defer exposure witness costs instead of truncating support |
| C19 | [2432c11](https://github.com/Koreapanda4444/DataParadox/commit/2432c11fb1f708ad1521b61e6dca81827c5d371d) | feat: summarize D07 robustness and D08 validation scope |
| C20 | [39964c1](https://github.com/Koreapanda4444/DataParadox/commit/39964c12956a7b5650f2f68da6c56266aec288d9) | feat: compute family-specific Pareto flip frontiers |
| C21 | [8d49ffd](https://github.com/Koreapanda4444/DataParadox/commit/8d49ffdeb429e9e914b70fe6ffd2f713653706db) | feat: add D04 influence and aggregated mean contracts |
| C22 | [bc965be](https://github.com/Koreapanda4444/DataParadox/commit/bc965bed17112075adf1f9e16508b914eb932f0f) | feat: add design-aware intervals and multiple-testing validation |
| C23 | [992ea98](https://github.com/Koreapanda4444/DataParadox/commit/992ea98ef88c2cdeff9ab4230b09bfabe4c7d152) | feat: persist holdout usage with fail-closed confirmation gates |
| C24 | [939d791](https://github.com/Koreapanda4444/DataParadox/commit/939d791f09ba8004c8f19d3f22d864e1c9ec01cb) | feat: render accessible detailed HTML and Markdown reports |
| C25 | [71aca4f](https://github.com/Koreapanda4444/DataParadox/commit/71aca4fb20f6236eb775e1f6467cb058a6a1b8c2) | feat: package atomic reproducible bundles and external indexes |
| C26 | [899a0c5](https://github.com/Koreapanda4444/DataParadox/commit/899a0c5acfa4830e5c1ffe01040afe7e14625409) | feat: gate redacted sharing across all export formats |
| C27 | [19cc9ad](https://github.com/Koreapanda4444/DataParadox/commit/19cc9ad71fd78ed4321825990ecc17624c2c3bb9) | feat: audit declared D05 time windows |
| C28 | [5818789](https://github.com/Koreapanda4444/DataParadox/commit/5818789b9f4b426c74b85f2b2256a37e41110d62) | feat: compare D06 aggregation grains |
| C29 | [efd7a60](https://github.com/Koreapanda4444/DataParadox/commit/efd7a60c8897ba523da17bff6e53c7769a55077b) | feat: expose scan profiles and public Python APIs |
| C30 | [b3923a0](https://github.com/Koreapanda4444/DataParadox/commit/b3923a0e01cbf5ec82df4a144a7bfaf04ee8e25d) | feat: diagnose D09 trend-induced correlation |
| C31 | [923bd33](https://github.com/Koreapanda4444/DataParadox/commit/923bd333ad37b00d018d1ccabfd37330cefbd180) | feat: compare D10 declared missingness policies |
| C32 | [cb22702](https://github.com/Koreapanda4444/DataParadox/commit/cb22702453b4e5159a0c5c81d38e61d257c80476) | feat: explain D11 small samples and D12 conditional rates |
| C33 | [3159137](https://github.com/Koreapanda4444/DataParadox/commit/31591377c46de0d8e0c9024a8696456617587954) | feat: unify D13 and D14 interpretation warnings |
| C34 | [4390382](https://github.com/Koreapanda4444/DataParadox/commit/4390382f52dc8cd02ef2f2b978dd294a0a8050dc) | perf: share bounded aggregate caches with safe cancellation |
| C35 | [15d21e4](https://github.com/Koreapanda4444/DataParadox/commit/15d21e491ec9fb5cb751e20f46807a0ec288cefb) | perf: measure scaling and planner losses on controlled workloads |
| C35-fix | [d244218](https://github.com/Koreapanda4444/DataParadox/commit/d24421871347b43c17ca1ff4973e18bd1829fd46) | fix: enforce planned identities costs and numeric claim boundaries |
| C35-fix2 | [e9414c0](https://github.com/Koreapanda4444/DataParadox/commit/e9414c05eb87cf28724bc2154cf7ccbe39867300) | fix: preserve excluded support accounting and safe baseline summaries |
| C36 | 이 문서를 포함한 최종 커밋 | docs: publish tested capabilities examples and final acceptance evidence |
