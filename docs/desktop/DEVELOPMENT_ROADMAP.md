# DataParadox Desktop D0~D6 확정 실행 로드맵

기준: 엔진 v1.8(산출물 1.7) + Desktop v1.0, 기존 main 0d37a2b. 기존 엔진/CLI/API를 유지한다.
Desktop은 `src/dataparadox/desktop/`에 추가하며 엔진 수학은 복제하지 않는다. 엔진 버전과 Desktop 버전은 별개다.

## 제품 화면·연결

| 화면 | 조작·데이터 원천 | 구현 시점 |
| --- | --- | --- |
| Home/Projects | 새/열기/최근/샘플, SQLite 프로젝트 메타데이터·원본 재연결 | C05~07 |
| Data Workspace | CSV/Parquet·파싱 옵션·연결/지문·드래그 드롭·프로파일·읽기 전용 bounded 페이지 | C07~09 |
| Analysis Setup | Metric 종류/grain/라벨/분모/노출량/가중·반복·의미 확인, Claim 관계/십진 임계/AST/분할/변환 | C10~11 |
| Run Center | scan/audit/전용 D05/06/09~12, 예산/실제 이벤트·불확정 진행·취소/실패/부분/완료 | C12~15 |
| Results Overview | 기준 효과/Claim·수학 D01·Witness·검증·완전성의 별도 영역 | C16 |
| Evidence Explorer | Findings/Evidence/Candidate의 앵커 연결, 조건부 표·분모·구성비/within 차트·세 프레임 | C17 |
| Alternatives | 계열별 Witness/최소성·Near-Miss 엄격 거리/경계·Pareto/대표 | C18 |
| Coverage/Validity | 모든 후보 카운터/네 등식·미열거·no-flip 상태·원장/설계/인과 제한 | C19 |
| History/Reports | 재개/재연결·실제 재현·외부 인덱스 번들·local_full 보고/명시 공유 검사 | C20~21 |
| Settings/Help | 한/영·system/light/dark·기본 예산/경로·접근성·버전/라이선스/개인정보 제거 로그 | C04~06, C25 |

## 단일 어댑터와 작업 프로토콜

`DesktopService`가 데이터/분석/검증/보고서/재현/전용 진단의 기존 모듈을 호출한다.
GUI는 typed `JobRequest`만 작업 프로세스에 전달하고 검증된 `JobEvent`/결과만 표시한다.
전송 프로토콜 `desktop_protocol_version=1`, 프로젝트 DB `desktop_project_schema_version=1`; 엔진 schema 1.7은 유지한다.

- JobRequest: job UUID, action enum, typed 설정/파일 참조, private staging 디렉터리.
- JobEvent: protocol/version, job ID, 단조 sequence, phase/status, 실제 완료 후보 수와 알려진 전체 수/null, 결과 파일 basename/지문.
- 원본 행·필터 상수·개인 라벨·절대 경로는 이벤트/로그에 넣지 않는다. 상세 결과는 사용자 로컬 private 파일에만 저장한다.
- Qt `QProcess`로 같은 배포 EXE의 `--worker` 모드 또는 개발 시 Python 모듈을 실행한다. CLI 자연어/stdout 추측 파싱은 없다.
- 데이터 파싱/프로파일/큰 표 쿼리/통계/보고/재현/프로젝트 이행은 작업 프로세스로 분리한다.
- 전체 크기를 증명하지 못하면 progress bar는 busy 상태, 후보 수/단계만 표시한다. 허위 %를 만들지 않는다.
- 취소 파일을 통한 협력적 취소와 bounded grace 후 해당 프로세스 종료를 지원한다. 강제 종료 결과는 완료로 확정하지 않는다.
- 종료코드/결과 지문/어댑터 검증 성공 후에만 프로젝트 실행 정본을 확정한다. 검증된 부분 결과만 partial로 보존한다.

## 프로젝트·보안 경계

프로젝트는 사용자가 고른 `.dpx` SQLite 메타데이터 파일과 동명 `.dpx.data` private 결과 디렉터리다.
원본은 참조한다. DB는 UUID/이름/시간/원본 위치·지문/파싱·설정/실행 상태·결과 참조/보고 경로·재현 사실을 저장하며 원시 행을 넣지 않는다.
원본 사본은 사용자가 명시 선택할 때만 만들고 복사 여부를 기록한다. 변경/이동 시 지문을 재검증하고 재연결한다.
원본이 달라진 과거 결과는 stale 표시하며 재사용 분석/재현은 차단한다. 과거 정본 자체는 삭제하지 않는다.

DB version migration 전 백업, unknown/newer schema 거부, 단일 writer/transaction, 실패 rollback을 검사한다.
사용자 경로와 프로젝트 내부 상대 결과 경로는 별도 검증한다. 결과/설정은 원자 저장하고 원본을 덮어쓰지 않는다.
로그는 whitelist 코드/단계/버전만 내보내며 raw exception/행/라벨/AST/경로/지문을 제외한다.
HTML/Markdown은 기존 reporter, 공유본은 기존 sharing policy만 사용한다. local_full은 공개 안전 파일로 표시하지 않는다.

## 기능별 순차 커밋·검증

원문의 C01~C26을 그대로 대응하되 의미 없는 빈 커밋은 만들지 않는다. 수정이 필요하면 Cxx-fix를 직후에 기록한다.
각 커밋은 관련 테스트와 누적 회귀 통과 뒤 1회 원격 반영한다. 원격 충돌이면 덮어쓰지 않고 중단·검토한다.

| 작업 | 구현 파일/연결 | 필수 검증 |
| --- | --- | --- |
| C01 / D0 | ENGINE_AUDIT·첨부 Desktop 원문 | latest HEAD/clean·133 회귀·CI·실제 지원/부재 확인 |
| C02 / D0 | 이 계약·IA·protocol/project/security·수용 계획 | 두 원문 전수 대응·범위/의존성 확인 |
| C03 / D1 | desktop 진입점·QApplication/MainWindow/sidebar/pages | GUI 부팅/탐색/종료·CLI/API 회귀 |
| C04 / D1 | i18n catalog·QSS·QSettings 기반 표시 환경 | 한/영 상태 번역·light/dark/system·접근성/scale |
| C05 / D1 | ProjectStore/Settings·SQLite schema/backup | 생성/닫기/재개·migration backup/rollback/미래버전·원시 행 부재 |
| C06 / D1 | Home/최근·새/열기/샘플·설정/Help | 실제 project lifecycle·원본 재연결·설정 영속 |
| C07 / D2 | import service·CSV/Parquet parse options/원본 검사 | 유효/무효·변경/권한/Unicode 경로·원본 보존 |
| C08 / D2 | bounded page query·QAbstractTableModel/fetchMore | 전체 Qt 복사 없음·페이지/정렬/필터·상한·지문 차이 차단 |
| C09 / D2 | profile/capability 진단 UI | 결측/분모/지원/의미/독립성 경고·원문 상태 일치 |
| C10 / D2 | Metric editor/import/export·kind별 필드 | 모든 kind/grain·가중/반복/라벨·확인 전 실행 금지 |
| C11 / D2 | Claim editor·십진수·AST builder·정책 | ±방향·엄격 경계·허용 열/변환·안전 import/export |
| C12 / D3 | typed DesktopService·Artifact validator·전용 분석 adapter | 기존 API 결과 동일·모든 활성 프로파일·변조/부재 보류 |
| C13 / D3 | worker/QProcess/JSONL events·Run Center | 실제 별도 PID·UI heartbeat·typed 이벤트·진행률 정직성 |
| C14 / D3 | cancel/interruption/recovery·atomic commit | 고아/부분파일 없음·중단/디스크오류·원본변조·재실행 |
| C15 / D3 | GUI form→worker scan/audit/전용 진단 연결 | GUI만 m0/.05/.10·scan·D05/06/09~12·재실행 |
| C16 / D4 | summary cards·state presenter | D01 strict와 Witness0 동시 표시·미시작/빈/부분·검증 구분 |
| C17 / D4 | evidence tables/tree/PyQtGraph·frame inspector | 정확 효과/분모/within+composition·앵커/지원·민감 표시 경계 |
| C18 / D4 | Witness/Near-Miss/Frontier 탭·계열 필터 | 35%/65%·다른 단위 분리·m 경계/partial·ID 참조 |
| C19 / D4 | Coverage/Validity inspector | 네 회계식·상태 문구·오류/보류/미열거·holdout/인과 제한 |
| C20 / D5 | history/reopen/reproduction jobs | 재현 사실/일치 분리·stale/missing/tamper blocked·재개 |
| C21 / D5 | report/bundle/shared exports·file dialogs | JSON/HTML/MD·external XOR·share gate·경로/덮어쓰기/노출 |
| C22 / D5 | cross-layer QTest/pytest-qt integration | 전체 승인 게이트·실제 클릭·에러/취소·event loop·보안 |
| C23 / D6 | PyInstaller spec·Inno Setup·native Windows package | 독립 EXE·schema/sample/Qt plugin 포함·설치/실행/제거 |
| C24 / D6 | Windows build+별도 clean smoke runner·CI artifacts | 설치된 EXE GUI 완주·재설치/upgrade·원본/프로젝트 보존·두 OS CI |
| C25 / D6 | 가이드/release/support/license notices·samples | GUI만 사용 가능·실제 지원/조건부/후속·클린 설치 안내 |
| C26 / D6 | 최종 성능/DPI/i18n/회귀·화면/패키지 증거 | 100k/1m bounded GUI·heartbeat·설치 EXE 전체 흐름·최종CI |

## 승인 조건과 증거

- Linux Qt offscreen에서 논리/이벤트/렌더/리소스/DPI를 검사하고 검증된 환경으로만 표기한다. Windows native installer는 별도 검사한다.
- Windows는 native GitHub Actions에서 PyInstaller/Inno Setup으로 빌드한다. 설치/기동 검사는 별도 새 runner에서 실행하며 사용자 시스템 Python/PySide 의존을 배제한다.
- Windows 10/11은 제품 목표다. CI의 실제 Windows 버전은 결과에 기록하고 실행하지 않은 OS edition을 시험 완료라고 하지 않는다.
- 설치된 EXE의 QTest 기반 시연: 새 프로젝트→샘플→의미 확인/Claim→m0 strict/Witness2→m.10 strict/Witness0/NearMiss2→Coverage→JSON/HTML→프로젝트 재개→실제 재현.
- 단독 package/installer·설치/제거/재설치/upgrade 로그·버전·OS·DLL/import origin·화면/재현 결과를 CI artifact로 보존한다.
- 엔진의 Golden/프레임 진리표/네 회계식·ID/미발견·재현/공유/holdout 회귀를 Desktop 전후 모두 통과시킨다.
- 구현·검증하지 못한 경로나 빌드는 미검증/실패로 남기고 전체 완료로 표시하지 않는다.

실제 진행은 `PROGRESS.md`, 최종 검증은 release acceptance 보고서와 CI 산출물로 기록한다.
