# DataParadox Desktop 1.0.0 — 최종 개발·검증 보고서

검증 소스: `717dc94f7beb14b16fc2e0833e5210d065ee82d5`. 저장소: https://github.com/Koreapanda4444/DataParadox

첨부한 v1.8 통합 개발 기준안과 Desktop v1.0 계획을 함께 적용했다. 원본 두 문서는 바이트 그대로 보존했으며 해시는 `validation/release.json`에 기록한다. 기존 엔진 0.1.0, CLI·Python API, Artifact 1.7은 유지한다. Desktop은 1.0.0, 프로젝트 SQLite 스키마와 작업 프로토콜은 각각 1이다.

## 기존 7단계 완료 보고의 검증

착수 시 HEAD `0d37a2b43b80046cd518a416a3cfbb7cce033bdc`와 원격이 일치했고 미커밋 작업이 없었다. 기존 133개 검사를 다시 실행하고 CLI/API/소스/커밋·Python 3.12/3.13 CI를 확인했다. 원래 엔진 개발 범위의 완료 증거는 확인했지만 설치형 GUI는 없었다. 상세 근거는 [ENGINE_AUDIT.md](ENGINE_AUDIT.md)에 있다.

GUI는 기존 엔진을 호출하는 단일 typed service와 별도 로컬 작업 프로세스를 사용한다. CLI 출력 문구를 파싱하지 않는다. 엔진의 수학을 복제하지 않고, 기존 API에 취소·진행 콜백 및 원래 파싱 설정을 유지하는 DatasetHandle 경로를 보완했다.

## 개발 범위와 연결 결과

| 단계 / 계획 | 구현 결과 | 검증 |
| --- | --- | --- |
| D0 / C01–C02 | 엔진 감사, 화면·저장·프로토콜·보안·수용 계약 | 원본 보존, 기준 회귀 및 CI |
| D1 / C03–C06 | PySide6 설치형 셸, 10개 화면, 한/영, 테마·접근성, QSettings, SQLite 프로젝트·최근·샘플 | 생성/재개/스키마 백업·미래 버전 거부·설정 영속 |
| D2 / C07–C11 | CSV/Parquet, 참조/명시 사본, 지문·원본 재연결, 읽기 전용 행/열 페이지·정렬·필터, 구조 프로파일, Metric/Claim/AST·설정 입출력 | Unicode 경로, 변경 입력 차단, 의미 미확인 실행 금지, 정확한 십진 임계값 |
| D3 / C12–C15 | 독립 프로세스, typed JSONL, 실제 단계/처리량, 예산·취소·중단 복구, 모든 활성 모드 | 별도 PID·GUI heartbeat·강제 종료/재시작·디스크 오류·부분 scan |
| D4 / C16–C19 | 독립 상태 카드, Evidence/관련 현상 연결, 정확값·분모·기여량·세 프레임, 계열별 Witness/Near-Miss/Frontier, 선언 공간·Coverage·검증/원장 | Golden 경계·ID·회계·민감 상세·정책·불완전 탐색 상태 일치 |
| D5 / C20–C22 | 이력·정본 재조회·실제 재계산, JSON/HTML/Markdown·재현 ZIP, 공개용 파생 요약 가드 | 정본 지문 보존, `not_run/blocked/matched/differed` 분리, 공유 차단 시 파일 미생성 |
| D6 / C23–C26 | Windows GUI/Worker/CLI 및 설치 프로그램, 별도 runner 업그레이드/재설치, 가이드·고지·지원표, 성능/DPI 증거 | 설치된 동결 EXE 전체 경로, 제거 후 사용자 파일 보존, 호스트 Python 경로 배제 |

주장 감사·scan 외에 기간창 D05, 집계 D06, 추세 D09, 결측/선택 D10, 소표본 D11, 조건부 확률 D12, 영향 D04, 순위 D07, 다중검정 D08을 GUI 입력부터 기존 엔진 결과까지 연결했다. D13/D14는 원래 역할대로 해석 위험 경고다. 고급 탐색 정책·표준화 참조 가중치·시간 기준 필터·Holdout 프로토콜 의도도 설정에 보존한다.

수학적 역전, Claim-flip, 탐색 완전성, 독립 통계 검증, 인과 상태는 독립적으로 표시한다. 부분 탐색을 전공간 미발견으로 표시하지 않는다. Holdout 검증은 기존 원장/프로토콜과 기준 Claim에만 적용하고 재사용을 차단한다. 재개한 프로젝트의 과거 원장 검사는 현재 검사로 표시하지 않는다.

## 검사 결과

- 전체 **164개 통과**: 기존 133개 엔진 검사 보존, OS IANA DB 없는 시간대 검사 추가, Desktop 통합/상태/보안/복구 검사 포함.
- 최종 소스의 Python 3.12 / 3.13 CI: 통과 — https://github.com/Koreapanda4444/DataParadox/actions/runs/51624966564
- 최종 Windows 빌드 / 기준 0.9 빌드 / 별도 clean smoke: 전부 통과 — https://github.com/Koreapanda4444/DataParadox/actions/runs/51624966507
- 설치 EXE는 m=0 strict/Witness 2, m=0.05 엄격 경계 미승격, m=0.10 strict/Witness 0/Near-Miss 2, 실제 차트, 4개 출력, 프로젝트 재개·정본 보존·실제 재계산, Parquet와 모든 활성 분석 모드를 검사했다.
- 독립 runner에서 0.9 설치 → 1.0 업그레이드 → 정본 재개/재계산 → 제거/사용자 파일 보존 → 재설치를 검사했다. Python 환경 변수와 PATH의 호스트 Python을 제거하고 의존성 경로가 동결 번들 내부인지 확인했다.
- Linux Qt offscreen에서 한/영 × 밝음/어두움 × DPI 100/150/200%(텍스트 150%)의 120개 페이지 상태를 확인했다. 작은 창에서도 스크롤로 실행 컨트롤에 접근한다.
- 검증 도중 발견한 Qt 객체 수명, 입력 `count` 열 충돌, 정책 왕복 누락, 저장 완료 후 전달 중단, 프로젝트 간 표시 잔존 및 민감 축 라벨 잔존 문제를 회귀 검사와 함께 수정했다. 로컬 필수 검사 실패는 커밋 전에 수정했고, 원격 빌드·CI 오류는 후속 수정 후 재검증했다.

성능은 합성 4열 CSV의 **GUI 가져오기·프로파일·미리보기** 측정이다. 전체 통계 탐색의 처리량이나 모든 하드웨어의 보장 수치가 아니다. 실제 측정값·CPU·환경·누적 RSS의 의미는 [performance-linux.json](validation/performance-linux.json)에 있다.

| 행 수 | 가져오기·프로파일·첫 미리보기 | 마지막 페이지 | 표시 셀 | GUI peak RSS | heartbeat 최대 간격 |
| --- | --- | --- | --- | --- | --- |
| 100,000 | 2.288s | 0.747s | 400 | 198.9 MiB | 109.3ms |
| 1,000,000 | 3.220s | 0.813s | 400 | 198.9 MiB | 23.9ms |


## 설치 파일과 증거

- [Windows 설치 프로그램·단독 실행 ZIP·SHA256·의존성 버전](<https://github.com/Koreapanda4444/DataParadox/actions/runs/51624966507/artifacts/17784601296>)
- [설치 EXE의 JSON 결과·스크린샷·설치/제거 로그](<https://github.com/Koreapanda4444/DataParadox/actions/runs/51624966507/artifacts/17784696930>)
- [별도 runner의 업그레이드·재설치 증거](<https://github.com/Koreapanda4444/DataParadox/actions/runs/51624966507/artifacts/17785131062>)
- [한국어 가이드](USER_GUIDE.ko.md), [English guide](USER_GUIDE.en.md), [지원 범위](SUPPORT_MATRIX.md), [릴리즈 노트](RELEASE_NOTES.md), [의존성 고지](THIRD_PARTY_NOTICES.md).

설치형은 setup EXE를 실행한다. 단독 실행은 ZIP 전체를 풀고 GUI EXE를 실행한다. Worker와 `_internal` 폴더를 분리하지 않는다. 별도 Python 설치가 필요하지 않다. 프로젝트는 `.dpx`, `.dpx.data`와 참조 원본 바이트를 함께 보관한다. 보고서/정본은 기본적으로 비공개 로컬 자료다.

## 실제 검증 범위와 한계

- 실제 네이티브 검증 OS: **Microsoft Windows Server 2025 Datacenter 10.0.26100 64-bit**. Windows 10/11 x64가 배포 목표이지만 개별 에디션·실기기·모든 GPU/보안 제품을 검사했다고 주장하지 않는다.
- Linux는 소스/offscreen 회귀·성능·DPI를 검사했고 실험적 동결 패키지의 offscreen 완주도 확인했다. 일반 Linux 설치형 배포 지원을 선언하지 않는다. macOS·ARM·32비트는 미검증이다.
- 설치 프로그램은 서명되지 않았으며 자동 업데이트는 이번 범위에 없다.
- CSV는 기존 엔진의 UTF-8 계약을 따른다. 미리보기는 페이지당 최대 200행/128열/10,000셀 및 셀 표시 길이 제한을 적용한다. 전체 원본 행을 Qt 아이템으로 복사하지 않는다. IPC 결과 파일 128 MiB, 프로젝트 메타데이터 64 MiB 등 명시적인 자원 가드가 있다. 원본·정본을 이 때문에 임의 삭제하지 않는다.
- 이력 화면은 최근 1,000개 기록을 조회한다. 원본은 기본 참조이며 이동/바이트 변경 시 재연결·재검증이 필요하다. 다른 입력의 과거 실행을 다시 계산하려면 그 원래 바이트를 연결해야 한다.
- scan/전용 프로필의 미지원 공유·ZIP은 제공하지 않는다. 로컬 JSON 재현과 로컬 보고서를 사용한다. 공유 요약은 노출 검사를 통과한 비재현 파생 자료다.
- 독립성·표본 설계·외부 모집단·인과관계를 데이터만으로 확정하지 않는다. 독립 검증/원장의 한계와 엔진에서 조건부 또는 후속으로 남긴 기능은 그대로 유지한다.

## 화면 증거

![Installed Windows overview](validation/native/overview-m0.png)

[Evidence](validation/native/evidence.png) · [Witness / Near-Miss / Frontier](validation/native/alternatives.png) · [Coverage](validation/native/coverage.png) · [History / reproduction](validation/native/history.png)

## 커밋과 원격 반영

C01–C26을 기능 단위로 구현하고, 발견된 연결·배포·복구·표시 문제를 별도 의미 있는 커밋으로 보완했다. 아래 각 커밋은 검사 후 `main`에 한 번씩 반영했다. 기존 41개 커밋은 보존했다. 계획 C01–C26 26개와 검증 보완 7개를 합친 개발·보완 33개와 확정 보고 문서 1개를 합쳐 34개가 추가되며 저장소 전체는 75개 커밋이다. 이 보고서·검증 증거 확정은 코드 변경 없는 별도 문서 커밋이다. 배포 바이너리의 소스는 위의 검증 소스 SHA로 고정한다.

| 순서 | 커밋 | 작업 |
| --- | --- | --- |
| 1 | `892d438` | docs: audit existing engine and desktop integration points |
| 2 | `00d95d3` | docs: freeze desktop UX and engine compatibility contract |
| 3 | `a6b8277` | feat(desktop): add PySide6 application entrypoint and navigation shell |
| 4 | `3f98eb9` | feat(desktop): add localization and theme infrastructure |
| 5 | `e1e1126` | feat(desktop): add project metadata store and settings persistence |
| 6 | `59e67f1` | feat(desktop): add project home and recent workspaces |
| 7 | `d6d3440` | feat(desktop): implement CSV and Parquet import workflow |
| 8 | `8e3c49e` | feat(desktop): add virtualized read-only dataset preview |
| 9 | `451f8a5` | feat(desktop): expose data profile and metric capability diagnostics |
| 10 | `768ea47` | feat(desktop): implement guided MetricSpec setup |
| 11 | `afda396` | feat(desktop): implement ClaimSpec audit setup |
| 12 | `4f07e10` | feat(desktop): integrate typed analysis adapter and artifact validator |
| 13 | `80dd1f0` | feat(desktop): implement isolated analysis jobs and progress reporting |
| 14 | `467fa97` | feat(desktop): add cancellation and interruption recovery |
| 15 | `9ab0ea7` | feat(desktop): wire scan and audit end-to-end |
| 16 | `24b70cb` | feat(desktop): create result summary with claim and math-status separation |
| 17 | `0e31fba` | feat(desktop): add subgroup evidence explorer and support charts |
| 18 | `b8fd751` | feat(desktop): add Witness Near-Miss and Frontier views |
| 19 | `a2478ab` | feat(desktop): implement search coverage and validity inspector |
| 20 | `e575fbc` | feat(desktop): add run history and reproducibility workflow |
| 21 | `a571ea0` | feat(desktop): integrate reports and permission-safe exports |
| 22 | `ff3a594` | test(desktop): add cross-layer golden and error-state integration suites |
| 23 | `3f45a12` | build(desktop): package Windows executable and installer |
| 24 | `16c60bb` | fix(build): resolve metadata path in native PyInstaller spec |
| 25 | `df11377` | ci(desktop): validate package builds and clean-machine smoke tests |
| 26 | `8973bdc` | fix(ci): hash completed Windows packages before writing checksum output |
| 27 | `8ed6985` | docs(desktop): add user guide release notes and support matrix |
| 28 | `3ad5345` | test(desktop): complete performance and release acceptance audit |
| 29 | `d24141c` | fix(desktop): preserve advanced search temporal and holdout contracts |
| 30 | `d8d9220` | fix(desktop): bundle timezone data and validate every native analysis mode |
| 31 | `bbb4372` | fix(desktop): preserve committed results when delivery is interrupted |
| 32 | `aeb2a09` | fix(desktop): clear private chart and form state between projects |
| 33 | `717dc94` | fix(desktop): connect evidence records and declared coverage details |

