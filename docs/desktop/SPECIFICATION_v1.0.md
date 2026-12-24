# DataParadox Desktop — 제품화 상세 개발 계획 v1.0

> 기준: **DataParadox 프로젝트 기획서 v1.8** 및 현재 저장소의 실제 구현 상태. 작성일: 2026-12-24.
> 문서 목적: 이미 개발된 것으로 보고된 Python 분석 엔진을 검증·보존하고, 사용자가 실제로 조작할 수 있는 **로컬 데스크톱 제품**으로 완성하기 위한 별도 개발 계획.
> 이 문서는 엔진 v1.8을 **대체하거나 수정하지 않는 확장 개발 기준**이다. 원본 기획서에서 대형 GUI를 초기 7단계 범위 밖으로 둔 결정을 존중하여, GUI 제품화는 **원래 7단계 이후의 독립 후속 작업**으로 정의한다.

## 1. 최종 제품 정의

- 정식 제품 형태: **DataParadox Desktop**, 서버 없는 로컬 설치형 통계적 결론 감사·민감도 분석 소프트웨어.
- 1차 정식 대상: **Windows 10/11 x64**. Linux는 별도 실행·패키징 시험 통과 시 제공. macOS는 후속 검토.
- UI: **Python + PySide6 (Qt Widgets)**. 표: `QTableView` + 자체 `QAbstractTableModel` 기반 지연 로딩. 그래프: PyQtGraph 우선, 지원하지 못하는 정적 통계 도표는 별도 검증된 렌더러 활용 가능.
- 기존 엔진: **Python + Polars + 통계 모듈 유지**. CLI, Python API, CSV/Parquet, JSON/HTML/Markdown, 재현 기능을 제거하지 않는다.
- 로컬 상태: 프로그램 설정은 `QSettings` 또는 기존 설정 저장 방식, 프로젝트/실행 이력은 **SQLite**(필요 최소한의 메타데이터만). 이것은 엔진 내부에 새 범용 DB를 추가하자는 요구가 아니다.
- 배포: 독립 실행 가능한 Windows 패키지(PyInstaller 등 실제 검증된 방식) + 설치 프로그램(Inno Setup 등), 버전 정보, 설치·제거, 실행 확인. 실제 빌드 환경에서 검증한다.
- 기본 한국어·영어 지원. 핵심 상태·오류·통계적 제약을 정확한 용어로 번역한다.
- 오프라인 우선; 계정, 서버, 클라우드 동기화, 원격 업로드, LLM 판정, 범용 플러그인 플랫폼은 범위 밖.
- **엔진 데이터 계약**은 기존 `artifact_schema_version=1.7`을 유지한다. GUI 전용 상태 DB/설정 스키마는 별도 버전으로 관리한다. 데스크톱 UI 출시를 이유로 엔진 산출물 스키마를 임의 상승시키지 않는다.

## 2. 핵심 사용 시나리오

1. 사용자가 DataParadox를 열어 **새 프로젝트 생성** 또는 기존 프로젝트 재개.
2. CSV/Parquet 파일을 선택하고 컬럼·자료형·결측·관측 단위·분모 관련 프로파일을 확인.
3. **Guided Metric Setup**으로 지표·분자/분모·A/B 비교·의미 정책을 확인. 자동 추정된 의미는 사용자 승인 전 확정하지 않는다.
4. **분석 모드** 선택: `scan` 자동 탐색 / `audit` 주장·허용 변환 명시 / 기존 결과 재현.
5. 분석 작업 실행. 진행 상태·경고·후보 수·예산·취소 가능성을 확인; UI는 멈추지 않는다.
6. 결과에서 **원래 결론 → 탐색 결과 → 수학적 역전 vs Claim-flip → 비용/지원량 → 설명 → 검증 상태 → 탐색 범위**를 탐색.
7. Witness/Frontier/Near-Miss의 자세한 수치와 해당 모집단·지표·제약을 확인. 미지원 기능은 결과가 없는 척하지 않고 `not_evaluated` 등 정확한 상태로 표시.
8. JSON/HTML/Markdown 보고서를 출력하거나 재현을 시작. 로컬 전체 정본과 외부 공유용 결과는 엄격히 구분.
9. 프로젝트를 다시 열면 원본 데이터 위치·지문 재검증 후 이전 실행 결과를 확인하거나 분석을 다시 수행.

## 3. 화면 IA / 기능 상세

### 3.1 Home / Projects
- 새 프로젝트, 최근 프로젝트, 기존 프로젝트 열기, 샘플 데이터 열기, 언어/테마 설정.
- 각 프로젝트는 이름·업데이트 시점·원본 연결 상태·마지막 실행 상태를 표시.
- 원본 CSV/Parquet는 **기본 복사하지 않고 참조**한다. 명시적으로 선택한 경우에만 별도 사본을 만들 수 있다. 프로젝트 파일에 원시 행을 저장하지 않는다.

### 3.2 Data Workspace
- 파일 선택/드래그 앤 드롭, 지원 형식 확인, 크기·열 수·행 수, 데이터 지문, 파싱 설정.
- 컬럼 타입/결측률/고유값·분포 미리보기, 읽기 전용 데이터 테이블, 샘플링 여부 명시.
- 대형 입력에서 전 행을 DataFrame→Qt 아이템으로 복사하지 않는다. 서버사이드/엔진측 페이지 단위 조회 또는 지연 접근을 사용한다.
- 원본 파일 변경/이동/권한 오류 때 연결 재설정·중단 안내; 데이터 무결성 확인 전 기존 결과를 재사용하지 않는다.

### 3.3 Guided Metric / Claim Setup
- `MetricSpec`의 종류·grain·비교 열/수준·분자/분모/노출량·양성 라벨·결측/가중/반복관측 정책을 종류별로 분기하여 안내.
- `scan`은 공개된 `auto_safe` 규칙만 자동 승인하며 모호한 의미는 `needs_confirmation`으로 보류.
- `audit`은 `ClaimSpec` 관계(A_gt_B/A_lt_B), `minimum_effect`, 등록 기준 필터, 허용 변환, 분할 열, 탐색 프로필을 설정.
- 지표·주장 설정을 가져오기/내보내기 가능. 제한된 AST/DSL만 허용하고 입력을 코드 실행으로 취급하지 않는다.
- 설정 요약에서 바뀐 estimand, 모집단, 비교 방향, 통계적 추론 가능성 경고를 표시.

### 3.4 Run Center / Task Control
- 시작 전 예상 후보 공간·예산·검색 프로필·확정되지 않은 의미 경고 제공.
- 실행 중 진행률은 실제 결정 가능한 구간에만 수치로 표시; 전체 크기 미상일 때는 단계와 처리량 중심의 불확정 진행 표시.
- 시작/취소/실패/완료/부분완료를 구분. 사용자 취소로 반쯤 써진 산출물을 완료로 보존하지 않는다.
- 복잡한 분석은 GUI 메인 스레드와 분리된 **로컬 작업 프로세스**에서 실행. 기존 API/CLI 재사용; 표준 이벤트 형태로 상태 전달하고 stdout 문자열 추측 파싱 금지.
- 작업 중 GUI 종료/충돌/원본 데이터 변조/디스크 부족 시 복구 가능한 결과만 정본으로 확정.

### 3.5 Results Overview
- 맨 위: 기준 결론/임계값/실제 효과/Claim 상태, 실제 수학적 역전, Claim-flip 상태, `validation_status`와 탐색 범위.
- `strict_simpson_reversal`, `partial_reversal`, `claim_flip_observed`, `near_miss`를 혼동하지 않음.
- 찾은 Finding 수, 평가한 후보 수, Witness 수, 미실행/미열거 수를 단위와 함께 표시.
- 결과와 화면의 모든 수치는 검증된 RunArtifact에서 도출; **UI가 통계를 재계산하거나 임의 반올림으로 부호를 판정하지 않음**.

### 3.6 Evidence Explorer / Visualizations
- 전체 vs 조건부 비교(분할 범주별 A/B 비율·분모), 비교 방향 변화, 구성비/within 기여 분해, 지원량 변화, 원본/변환 프레임 비교.
- 효과값·단위·임계값·정확 계산값/표시 반올림값을 구분.
- Minimal Witness는 변환 계열별로 최소 비용과 최소성 입증 범위를 제시. `stratify`와 `exclude_whole_stratum` 비용을 하나의 절대 랭킹으로 혼합하지 않는다.
- Near-Miss는 **엄격 반대 임계값까지의 거리**, 경계에 놓인 경우 `boundary_not_flipped`, 부분 탐색이라면 검사한 후보 내 최선만 표기.
- Frontier의 정식 지원 여부는 실제 엔진 상태에 따르며 미구현/부분 탐색을 완료로 위장하지 않는다.
- 여러 D01/D02/D07 Evidence가 하나의 현상에 연결될 수 있으며 서로 다른 실제 후보 모집단은 섞지 않는다.
- 표·차트 데이터는 서버로 전달하지 않고 로컬에서 표시; 사진/스크린샷 및 공유 파일의 민감 데이터 정책도 고려.

### 3.7 Search Coverage & Validity
- 후보 생성·실행·부적격·보류·예산 미실행·오류·미열거 공간을 구별해서 표시.
- `no_flip_within_declared_space`, `no_flip_in_evaluated_candidates`, `empty_declared_space`, `no_eligible_candidates`, `not_started`, `indeterminate`를 개별 문구로 표시.
- 통계적 계산 사실 / 표본추론 / 인과관계의 한계를 독립적으로 설명; 신뢰도 0~100 단일 점수 금지.
- 모집단 변경·사후 분할·holdout 재사용·원장 상태·사용자가 승인하지 않은 변환 여부를 확인 가능.

### 3.8 History / Reproduction / Reports
- 로컬 실행 이력: 원본 지문·설정 지문·run ID·시간·상태·보고서 파일 경로·정본 검증 상태.
- 프로젝트 이력은 재현한 사실 자체와 그 결과가 일치했는지를 별도로 저장 (`not_run`/`blocked`/`matched`/`differed`).
- `local_full` JSON과 재현 번들은 개인 정보가 담길 수 있어 기본적으로 **공개/공유 안전 파일로 표시하지 않는다**.
- `share_redacted`는 이미 엔진에서 지원하는 경우에만 안전성 검증 뒤 제공. 미지원이면 공유 가능한 것처럼 버튼을 배치하지 않는다.
- HTML/Markdown 보고서의 프레임·Claim·검증·회계 상태가 JSON 정본과 일치해야 한다.

### 3.9 Settings / Help
- 한국어/영어, 시스템/밝음/어두움 테마, 기본 출력 경로, 분석 예산, 작업 경고, 접근성 옵션.
- 분석 예산의 무리한 증가·파일 저장 경로·원본 공개 시 위험 경고.
- 버전/빌드/라이선스/의존성, 샘플 프로젝트, 로그 내보내기(민감 데이터 제거) 및 오류 보고 경로.

## 4. 설계·구현 아키텍처

```text
DataParadox Desktop (PySide6 Qt Widgets)
 ├─ Shell / Navigation / Pages / i18n / Themes
 ├─ Presentation Models (Metric, Claim, RunArtifact, Table, Chart)
 ├─ Desktop Application Services
 │   ├─ ProjectStore (SQLite metadata)
 │   ├─ LocalInputResolver (file refs + fingerprints)
 │   ├─ AnalysisJobManager (child process, progress, cancel)
 │   ├─ ArtifactReader + ContractValidator (read-only)
 │   └─ Export/Reproduction/History services
 └─ Existing DataParadox core
     ├─ Data Loading / MetricSpec / ClaimSpec
     ├─ Planner / D01–D14 / D08 / Holdout ledger
     └─ RunArtifact v1.7 / CLI / Python API
```

- UI ↔ 엔진 사이에는 **단일 typed adapter/service**를 두고 CLI 출력 문구를 파싱하지 않는다. UI는 engine domain type의 얇은 표시 계층이어야 한다.
- 우선 기존 API/CLI의 실제 재사용 가능 범위를 점검한다. 장시간 실행은 외부 작업 프로세스와 JSONL 진행 이벤트 프로토콜(별도 전송 프로토콜, RunArtifact 스키마와 무관)을 권장.
- 전체 작업 성공 전 임시 결과 파일은 원자적으로 정본으로 교체하지 않는다. 취소 중 체크포인트 보존은 엔진이 안전하게 제공하는 경우에만 허용.
- 로그와 예외는 원본 행·필터 값·희소 셀·절대 경로를 실수로 노출하지 않도록 등급별 제어.
- 저장소 내 모듈/패키지는 **기존 구조에 적응**하여 추가하고 GUI를 위해 엔진을 복제하지 않는다.
- UI 스레드에서 Polars 집계, 대량 파일 파싱, 장시간 SQLite 마이그레이션을 수행하지 않는다.
- 테이블은 `QAbstractTableModel` 기반 read-only 가상화. 정렬/필터는 필요하면 엔진 측 제한 조회로 처리하고 단일 UI 모델에 전체 파일을 메모리 적재하지 않는다.

## 5. 범위 관리

### 정식 Desktop 1.0 필수
- 설치형 GUI 실행, 프로젝트 관리, CSV/Parquet 열기, 프로파일 및 유효성 안내.
- MetricSpec/ClaimSpec 설정, scan/audit 실행, 장시간 작업 분리·취소, 실행 이력.
- 기존 엔진이 제공하는 모든 활성 탐지·Witness·Near-Miss·Frontier·Coverage·검증 상태 접근.
- 핵심 결과 테이블/차트/설명, 원본/조건부 대비, 임계 경계 및 분할/모집단 변경 문구 정확성.
- JSON/HTML/Markdown/재현 출력(기존 기능과 동등), 보안·노출 가드.
- 한국어·영어, 라이트/다크, 키보드 탐색·텍스트 라벨 등 기본 접근성.
- Windows x64 실행·설치·제거·업그레이드 검증. CLI/Python API 회귀 통과.

### 조건부 또는 후속
- Linux 패키지는 OS별 통합 시험이 통과한 이후 지원 명시; macOS는 후속.
- 자동업데이트, 온라인 공유, 계정, 서버, 협업, 클라우드, 휴대폰 앱, Excel 편집기, 대형 BI 플랫폼 기능은 이번 범위가 아님.
- v1.8의 후속 선택 기능(Audit Diff/Redundancy-aware Search)의 존재만으로 GUI에서 구현 완료라고 주장하지 않는다.

## 6. 상세 Work 실행 단계 및 제안 커밋 로드맵

> 다음 번호는 **착수용 세부 작업 단위**다. Work는 실제 저장소를 확인하여 이미 구현된 것은 보존·검증만 하고, 유효하지 않은 빈 커밋을 만들지 않는다. 단계 의존성에 따라 분리·합병할 수 있지만 **범위를 누락해서는 안 된다**. 각 유효 커밋은 테스트 후 1회 푸시 원칙.

### D0 — 현재 상태 감사 및 제품화 계약
- **C01** `docs: audit existing engine and desktop integration points` — 최신 원격·로컬·CI·현행 CLI/API·Artifact 기능표, 미구현/미검증 목록.
- **C02** `docs: freeze desktop UX and engine compatibility contract` — UI IA, 앱-엔진 어댑터, 프로세스/진행 이벤트, 저장/보안 경계, 수용 테스트 확정.

### D1 — GUI 기반 구조
- **C03** `feat(desktop): add PySide6 application entrypoint and navigation shell` — 부팅, 종료, 기본 화면, 오류 처리.
- **C04** `feat(desktop): add localization and theme infrastructure` — 한국어/영어, 라이트/다크, 시스템 글꼴·DPI 대응.
- **C05** `feat(desktop): add project metadata store and settings persistence` — SQLite 메타데이터·스키마 이행/백업·설정.
- **C06** `feat(desktop): add project home and recent workspaces` — 생성/열기/최근 목록/데이터 경로 복구.

### D2 — 데이터 및 분석 설정
- **C07** `feat(desktop): implement CSV and Parquet import workflow` — 파일 검증·지문·실패 안내.
- **C08** `feat(desktop): add virtualized read-only dataset preview` — 페이지/지연 조회, 메모리 상한.
- **C09** `feat(desktop): expose data profile and metric capability diagnostics` — 자료형·분모·지원량·결측·제약.
- **C10** `feat(desktop): implement guided MetricSpec setup` — 의미 확정·검증·설정 가져오기/내보내기.
- **C11** `feat(desktop): implement ClaimSpec audit setup` — 기준·임계값·허용 변환·분할·사전 게이트.

### D3 — 분석 실행 및 상태
- **C12** `feat(desktop): integrate typed analysis adapter and artifact validator` — 기존 엔진 API/CLI·RunArtifact 검증.
- **C13** `feat(desktop): implement isolated analysis jobs and progress reporting` — 백그라운드 **로컬 프로세스**, UI 응답성.
- **C14** `feat(desktop): add cancellation and interruption recovery` — 취소/오류/중단/원본 변경/임시파일 정리.
- **C15** `feat(desktop): wire scan and audit end-to-end` — 실제 데이터 입력→결과 생성, 회귀 검증.

### D4 — 결과 분석 UX
- **C16** `feat(desktop): create result summary with claim and math-status separation` — 수학적 D01 vs Claim-flip/검증 상태.
- **C17** `feat(desktop): add subgroup evidence explorer and support charts` — 그룹별 값·분모·분할·기여량.
- **C18** `feat(desktop): add Witness, Near-Miss and Frontier views` — 비용계열·임계거리·완전성.
- **C19** `feat(desktop): implement search coverage and validity inspector` — 회계·미탐색·보류·holdout·모집단.

### D5 — 프로젝트·재현·보고서
- **C20** `feat(desktop): add run history and reproducibility workflow` — 실행 기록·재현 상태·오류 안내.
- **C21** `feat(desktop): integrate reports and permission-safe exports` — JSON/HTML/Markdown·로컬 vs 공유 경계.
- **C22** `test(desktop): add cross-layer golden and error-state integration suites` — 수학/회계/ID/GUI 동기화/취소/유출 방지.

### D6 — 배포·품질·완료 판정
- **C23** `build(desktop): package Windows executable and installer` — 파일 포함, 경로, 설치/제거 검증.
- **C24** `ci(desktop): validate package builds and clean-machine smoke tests` — CI 파이프라인과 필수 실행 검사.
- **C25** `docs(desktop): add user guide, release notes and support matrix` — 사용자 실행·제한·상태 안내.
- **C26** `test(desktop): complete performance and release acceptance audit` — 대량 데이터·메모리·DPI·언어·회귀·증거 수집.

## 7. 테스트/승인 게이트

1. **엔진 회귀:** v1.8 §18.6의 Golden m=0/0.05/0.10, 프레임 진리표, Claim/Witness 분리, Manifest 회계, 미발견 상태, 재현/holdout 제약 유지. 새 GUI 적용 전후 결과가 일치.
2. **입력·설정:** 유효/무효 CSV·Parquet, 0 분모, 전부 결측, 큰 수, 문자열 라벨, 반복/군집 불확실 데이터. 의미 자동 확정·검증 상태 부당 승격 0건.
3. **실행 UX:** 느린 분석에서도 창 응답, 취소 후 고아 프로세스·임시 결과 처리, 실패 뒤 안전한 재실행, 동시 실행 경합 처리.
4. **표·그래프:** 대형 데이터셋에서 GUI의 페이지 조회·렌더링·최대 메모리 실측. 그래프 수치/단위/분모/유효 범주를 Golden과 비교.
5. **참조 정합성:** Candidate/Witness/Evidence/Phenomenon ID와 계수가 GUI 표·차트·보고서에서 누락/중복되지 않음.
6. **상태 문구:** D01 수학적 역전과 Claim-flip, 부분 미탐색과 전공간 완전 미발견, 기술적 탐색과 독립 검증의 구분을 한국어/영어 모두 검증.
7. **데이터 안전:** 파일 경로 탈출, 임의 실행식, HTML 인젝션, 내보내기 희소 셀/합계 차분/라벨/해시/경로 노출, 원본 변경, 읽기 권한 문제.
8. **재현:** 프로젝트 재개·원본 지문 차이·번들 손상/누락 시 `blocked`; 실제 재계산 일치일 때만 `matched`.
9. **설치:** 완전히 깨끗한 Windows 환경에서 GUI 기동, 파일 로드, Golden 분석, 보고서 출력, 설치·제거·재설치 및 버전 표시.
10. **지원 범위:** Linux/기타 OS는 해당 환경 빌드·실행 증거 없으면 지원으로 표시하지 않음. 성능 수치는 하드웨어·버전·데이터 종류와 함께 보고.

### 핵심 시연 완주 조건

- 설치된 EXE에서 새 프로젝트 생성 → 샘플 CSV 로드 → Metric/Claim 설정 → `m=0` D01 strict + Witness 2건 확인 → `m=0.10` strict 유지 + Witness 0건 + Near-Miss 2건 확인 → Coverage/경고 확인 → HTML/JSON 내보내기 → 프로젝트 종료/재개 → 동일 입력 재현까지 **GUI만으로** 수행 가능.
- 실제 소스·테스트·CI·산출물과 함께 명시적으로 실패/미지원/보류 기능을 목록화. **GUI 외형만 완성되고 핵심 분석 흐름이 작동하지 않으면 완료가 아님**.

## 8. 최종 산출물

- 실제 수정한 저장소와 커밋 로그, 원격 반영 결과, CI 결과.
- Windows 설치 프로그램 및 단독 실행 패키지(검증된 방식), 샘플 프로젝트/데이터, 사용자 가이드.
- GUI 스크린샷 및 실행 시연/검증 결과, 테스트 결과 요약, 성능·메모리 측정표, 미검증/미지원 기능 목록.
- v1.8 원본 분석 엔진 계약과 호환성 테스트 결과, GUI 개발 시 별도 도입한 설정/프로젝트 스키마 기록.

## 9. Work 전달용 실행 지시

> 첨부한 **DataParadox v1.8 통합 개발 기준안**과 **DataParadox Desktop 제품화 상세 개발 계획 v1.0**을 모두 읽어라. v1.8은 기존 분석 엔진의 규범 정본이고, Desktop v1.0은 그 이후 제품화 후속 작업이다. 기존 소스와 테스트·CLI·API·D01~D14·RunArtifact(1.7) 결과를 보존하라.
>
> 먼저 현재 저장소/브랜치/HEAD, 원격과 로컬 차이, 미커밋/미추적 파일, CI, 실제 동작을 검사해 기존 Work의 '7단계 완료' 주장을 독립 검증하라. 저장소 URL/원격 권한이 확인되지 않으면 임의의 새 저장소나 브랜치를 만들어 완료로 선언하지 마라. 원격에 없는 로컬 변경을 초기화하거나 덮어쓰지 마라.
>
> 이어서 위 Desktop D0~D6 및 C01~C26을 현재 코드에 맞게 정밀화하고, 완료/미완료·중복·의존성·검증 증거를 정리한 후 **순차적으로 실제 구현, 독립 테스트, 기능 단위 커밋 및 커밋별 푸시**까지 진행하라. 임의로 커밋 수를 맞추지 마라. 기존 엔진 수학을 GUI 안에 복제하지 마라. UI는 검증된 JSON 정본을 표시하고, 명확하지 않은 의미나 통계 추론 결과를 임의 확정하지 마라.
>
> 최종적으로 설치형 Windows 프로그램에서 프로젝트 생성→CSV/Parquet 분석→Claim Audit→Witness·Near-Miss·Frontier·Coverage 확인→보고서 출력→재현의 전체 경로가 실제로 작동하는지 증거를 제시하라. 정식 지원을 주장하는 운영체제마다 실제 실행·설치 검증을 수행하고, 검증하지 못한 기능·환경은 미지원/미검증으로 표시하라. 사용자에게 필요한 수동 설정과 파일도 정리하라.
