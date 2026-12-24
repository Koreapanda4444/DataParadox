# Desktop 실행 기록

| 작업 | 상태·실제 증거 |
| --- | --- |
| C01 | 엔진 감사: 기존 HEAD/원격 일치·clean, 회귀133 통과, Python3.12/3.13 CI 성공. 원문 보존 |
| C02 | Desktop D0~D6/C01~C26·전 화면·단일 서비스·작업/DB/저장/보안·Windows 승인 계약 확정 |

다음 작업은 C03이며 아직 GUI·Windows 설치 완료를 주장하지 않는다.

C03: Qt Widgets 실제 MainWindow·10개 화면 탐색·전용 Desktop 진입점·종료·버전 및 CLI 공존 구현.
pytest-qt에서 창 생성/페이지 전환/종료와 기존 엔진 누적 회귀 검증. CI에 desktop 의존성과 offscreen 환경을 추가.

C04: 한/영 UI·통계 상태 카탈로그, system/light/dark·폰트 배율·지속 표시 설정·접근 가능한 native QSS 구현.
검증: 실제 창의 언어/테마 교체·엄격 역전/Claim/부분 미발견 상태 번역 분리·설정 roundtrip 통과.

C05: SQLite 메타데이터/별도 private 정본 파일·스키마 백업/transaction·단일 실행·중단 회복·설정/민감정보 제거 로그 구현.
검증: 프로젝트 재개/설정 영속·migration backup·미래 schema 거부·동시 실행 거부·로그 경로/행/지문 비노출 통과.

C06: 실제 프로젝트 새로 만들기/열기/최근/샘플·메타데이터 재개·설정/도움말/의존성 고지·로그 내보내기 화면 연결.
검증: 프로젝트 ID 유지·샘플 의미 미확정 유지·최근 목록/표시 설정 영속·창 회귀 통과. 큰 작업은 C13에서 worker로 이관한다.

C07: CSV/Parquet·파싱 옵션·드래그 드롭·지문/연결 상태·동일 바이트 재연결·명시 사본·샘플 입력 연결.
검증: Unicode 경로/원본 불변/Parquet·명시 사본·지문 변경 차단 통과. 기본 동작은 원본 참조다.

C08: read-only QAbstractTableModel·원본 동일 바이트 기반 lazy 페이지/정렬/AST 필터·행/열 페이지·최대10,000 display 셀 구현.
검증: 10,000행 입력에서 50행만 모델 보존·정렬/필터·Qt 편집 불가·원본 변경 차단 통과. 전체 DataFrame을 Qt item으로 복사하지 않는다.

C09: 프로파일 표·결측/고유값/자료형·bounded 분포 미리보기·계산/방향/추론 지원 매트릭스 UI 연결.
검증: 1,200행에서 분포는 명시한 첫1,000개 값만 사용·의미 structural 유지·추론 자동 승격 없음·차트는 서비스 count만 표시.

C10: 모든 Metric kind/grain·A/B/양성음성/분모·노출 단위/기간·빈도/설계 가중·개체/군집/시간·정밀도·결측·의미/독립성 확인 폼 구현.
설정 import/export 및 프로젝트 저장 연결. 검증: 확인 전 실행 금지·sample 정확 매핑·kind 변경 시 재확인·평균 계약 분리 통과.

C10 검증 중 Qt QPaintDevice.metric 가상 메서드와 설정 accessor 이름 충돌을 발견하여 metric_spec으로 수정. 테마는 Qt 지침에 따라 QSS 폰트만 적용하고 setFont와 혼용하지 않는다. 실패한 변경은 게시하지 않았다.

C11: Claim 방향/손실 없는 십진 임계·승인 분할/두 변환·결측/검색 프로필·재귀 and/or/not 및 typed 비교 AST builder 연결.
검증: m=.1000→.1·계열/분할 정확성·중첩 AST·설정 import/export·기준은 실행 전 미평가라는 문구 유지 통과.

C12: 단일 typed DesktopService·독립 IPC1 모델·audit/scan/전용 D05/06/09~12/영향/순위/검정 adapter·프로파일 검증 연결.
근거 있는 엔진 보완: 선택적 progress callback과 scan의 DatasetHandle/협력 취소 전달을 추가. 기존 수학/ID/schema1.7은 유지.
검증: 같은 core 실제 m.10 결과·typed 단계/실제 후보 수·비공개 경로 이벤트 비노출·엔진 회귀 통과.

C13: 동일 EXE/모듈의 별도 QProcess worker·strict JSONL IPC1·원자 결과/지문·500개 bounded 이벤트·Run Center 연결.
CSV/Parquet inspect/preview가 UI 스레드 밖에서 실행된다. stdout 자연어 파싱 없이 typed sequence/identity만 허용.
검증: 실제 다른 PID·Qt10ms heartbeat·단계 이벤트·bounded 결과·작업 staging 정리·기존 회귀 통과.

C14: 협력 취소+2초 grace 후 해당 worker 종료·idempotent cancel·중단/오류 staging 정리·프로젝트 세션 락·원본 변경 watcher 연결.
프로젝트 open/migration은 worker에서 수행하고 완료 전 기존 프로젝트를 보존한다. 실행 중 종료는 확인 후 비동기 취소한다.
검증: 즉시 취소/강제 종료 뒤 안전한 재실행·staging/고아 방지·디스크 부족 민감정보 제거 실패 이벤트·미완성 정본 비게시 통과.

C15: GUI→typed worker→기존 scan/audit→검증 정본/프로젝트 이력의 전체 경로 연결. 실제 예산·프로필·의미 확인을 적용.
D05/06/09~12·D04 영향·D07 순위·D08 검정의 native 전용 폼/시나리오/설정 import/export도 연결했다.
검증: GUI 클릭만으로 sample m0 Witness2→m.10 strict 유지/Witness0/NearMiss2→독립 scan 프로파일·private 정본 저장 통과.

C16: 검증 정본의 baseline/수학 D01/Claim-flip/검증/Coverage/인과를 독립 카드와 단위별 카운터로 표시.
scan은 지표별 선택·사전 Claim 해당 없음, 전용 분석은 초기 audit 판정을 상속하지 않는다. 정확 유리수와 표시값을 구분.
검증: strict+Witness0+전공간 유효 Claim 미역전+not_validated의 동시 표시·정확43/240·m.1 보존 통과.

C17: 가상화 Finding 목록·같은 현상의 Evidence 링크·다른 모집단 related link·후보 선택·조건부 수치/지원량/정확값·within/composition 차트·세 프레임 inspector 연결.
전용 프로파일도 구조화 상세 트리로 접근 가능. 희소 상세/원래 라벨은 로컬 민감정보 표시 확인 후만 연다.
검증: 차트의 -0.05·두 범주·3프레임·앵커/근거 참조와 기본 희소 비노출 통과.

C18: 系열별 Witness/최소성·Near-Miss 거리/엄격 경계/평가 범위·기존 Pareto 참조 표·단위가 다른 별도 계열 차트 연결.
검증: Witness4·제외계열 비용.35/.65·m.05 Near-Miss2/거리0/boundary_not_flipped·참조 ID·기본 희소 억제 통과.

## C19 — Coverage & validity
- Manifest 전체 회계·미열거 공간·보류/오류/예산 미실행·각 후보의 세 모집단 프레임을 정본 그대로 검사한다.
- 탐색 결과·표본추론·인과관계는 독립 영역으로 유지한다. 부분 탐색을 전공간 미발견으로 승격하지 않는다.
- 기존 Holdout 원장 초기화/기대 ID 검사/명시적 프로토콜 등록/기준 Claim 검증을 작업 프로세스에 연결했다. 재사용 차단과 로컬 원장의 외부 교체 한계를 유지한다. Holdout 결과는 기존 탐색 정본을 덮어쓰지 않는다.

## C20 — History & reproduction
- SQLite 실행 이력·원본/설정/정본 지문·정본 검증·내보내기 경로와 재현 실시 여부/비교 결과를 분리 표시한다.
- 정본을 작업 프로세스에서 검증해 다시 열고, 실제 원본 바이트 검증 후 기존 엔진으로 재계산한다. 누락/변경 입력은 `blocked`, 실제 비교만 `matched/differed`다.
- scan 및 모든 활성 특수 분석의 재현 경로를 연결하고 파싱 설정이 있는 DatasetHandle도 보존한다.
- 프로젝트 재개 시 모드/예산/고급 설정 복원, 새 원본의 의미 재확인, 프로젝트 전환 시 이전 결과 화면 초기화를 보완했다.
- 전체 GUI 회귀 중 페이지 교체 시 부모가 없는 Python 테이블 모델의 수명 충돌을 발견했다. 모든 표시 모델을 해당 View의 Qt 자식으로 소유하게 수정해 페이지 소멸 시에도 모델 수명을 보장했다.

## C21 — Reports and safe exports
- 이력 화면에서 JSON/HTML/Markdown, audit 재현 ZIP(embedded/external index), ZIP 재계산을 기존 엔진에 연결했다. 원본/프로젝트와 겹치거나 이미 존재하는 출력은 거부한다.
- scan·특수 분석의 로컬 JSON/HTML/Markdown도 정본 수치·상태 전체를 보존해 제공한다. 기존 코어가 지원하지 않는 해당 프로필의 공유/ZIP은 활성화하지 않고 JSON 재현을 사용한다.
- 공유 파생 요약은 명시적 맥락·분류·파생 상태 공개 승인 및 최소 지원량 검사를 통과한 경우에만 생성한다. 차단 시 파일을 만들지 않으며 비공개 정본과 재현 불가능한 공유본을 구분한다.

## C22 — Cross-layer acceptance
- 실제 GUI 버튼 → 프로세스 → 정본 → 한국어 경로의 JSON/HTML/Markdown/ZIP → 프로젝트 이력까지 통합 검사했다.
- scan의 내부 부분 탐색 상태를 실행 이력까지 전달하도록 보완하고, 예산 0을 완료 탐색으로 표시하지 않는 검사를 추가했다.
- 모든 지표 의미 필드 변경 시 사용자 확인을 해제한다. 분리자 설정을 가진 특수 분석의 실제 재현 및 바이트 변경 차단도 검사한다.
- 사전 후보 수는 계획 전 미상임을 명시하고 큰 예산 경고를 제공한다. 기존 Golden·회계·프레임·ID·노출·취소 회귀 검사는 유지한다.

## C23 — Native packaging
- Windows 전용 PyInstaller one-folder 빌드에 GUI/작업 프로세스/기존 CLI를 함께 포함한다. Qt 플러그인, 스키마, 샘플, 의존성 메타데이터/라이선스, 버전 리소스, 빌드 지문을 포함한다.
- Inno Setup 사용자 단위 x64 설치·시작 메뉴·선택적 바탕화면·제거를 구성했다. 0.9.0은 실제 업그레이드 검증용 첫 빌드 기준이다.
- 설치된 EXE 자체의 `--acceptance`가 Qt 키보드/마우스 조작으로 Golden 두 경계·차트/범위·4개 출력·프로젝트 재개·실제 재계산을 수행하고 스크린샷/OS/동결 의존성 경로를 기록한다. 소스 환경의 동일 시나리오는 통과했다.
- 연속 분석 직후 이력 선택이 이전 실행에 남는 문제를 이 시나리오에서 발견해 최신 실행을 선택하도록 고쳤다.
- 원격 Linux CI의 Qt 로딩 실패 원인은 `libEGL.so.1` 누락이었다. offscreen 검사에 필요한 OS 라이브러리 설치를 추가했다. Windows 네이티브 결과는 CI 실행 후 별도 확정한다.

## C24 — Clean-machine CI and upgrade
- Desktop 버전을 1.0.0으로 올리고 엔진 0.1.0/Artifact 1.7/프로젝트 DB 1/IPC 1은 유지한다.
- 별도 Windows runner는 Python 설치/의존성 설치 없이 배포 아티팩트만 받아 실행한다. 실행 시 Python 환경 변수와 PATH의 호스트 Python을 제거하며, 실제 임포트가 번들 내부인지 확인한다.
- 고정된 실제 0.9.0 소스로 업그레이드 기준 설치 파일을 재빌드해 아티팩트 만료에 의존하지 않는다. 0.9 설치·GUI 완주 → 1.0 덮어설치·정본 보존·재계산 → 제거·사용자 프로젝트 보존 → 재설치를 검사한다.
- 검사하는 Windows runner의 실제 OS 이름/버전은 JSON으로 기록한다. 개별 Windows 10/11 에디션의 수동 검증을 대신한 것으로 표시하지 않는다.

## C25 — Product documentation and offline help
- 한국어·영어 전체 사용 가이드, 릴리즈 노트, 실제 검증 범위 지원표, 원본 라이선스를 임의 부여하지 않는 의존성 고지를 추가하고 프로그램 내부 도움말에 포함했다.
- 주요 전용 진단 입력·작업 단계·지표 결측 정책 번역과 메뉴 재번역을 보완했다. 최근 프로젝트에 마지막 실행 상태와 재검증 필요 표시를 추가했다.
- 민감 상세를 승인한 합성 샘플 차트도 설치형 수용 시나리오에서 확인하도록 강화했다. Holdout의 예외 문자열은 안전한 이유 코드만 전달한다.

## C26 — Performance, DPI and acceptance
- 10만/100만 행 합성 CSV의 실제 GUI 가져오기·프로파일·페이지 조회를 측정했다. 100만 행에서도 Qt 모델은 100행/400셀, GUI RSS high-water 약 199 MiB (후속 설정 보완·기본 테마 적용 재측정)를 유지했다. 범위와 하드웨어·프로세스별 측정은 validation/performance-linux.json에 기록한다.
- 한국어/영어 × 밝음/어두움 × DPI 100/150/200%(텍스트 150%)의 120개 페이지 상태를 확인했다. 페이지 스크롤로 작은 창에서 실행 버튼까지 도달한다.
- 1000개를 넘는 구조화된 결과를 잘라 버리지 않는 지연 탐색을 추가했다. 대량 검사에서 발견한 `count` 열의 Polars 미리보기 이름 충돌을 고치고 회귀 검사했다.
- 최종 소스 GUI 수용 시나리오는 m=0/0.05/0.10, 실제 합성 차트, 4개 출력, 재개/재현, Parquet 및 설정 가져오기까지 통과했다. 기존 코드에서 만든 Linux 독립 패키지의 offscreen 재현도 통과했지만 일반 Linux 설치형 지원으로 선언하지 않는다.
- 설치된 Windows 1.0 EXE의 첫 native acceptance가 통과했다. C26의 최종 Windows 패키지 및 clean upgrade/reinstall 결과는 원격 작업이 끝난 뒤 확정 보고서에 추가한다.

## Contract preservation follow-up
- 최종 설정 왕복 검토에서 전용 시간 분석의 기준 필터, Claim의 Holdout 프로토콜 의도, 고급 탐색 정책 일부가 GUI에서 보존되지 않는 것을 발견했다.
- 시간/집계 기준 AST, 탐색 생성 제한·최소 분모·지원 경고·계열별 Top K·시드·캐시·표준화 참조 가중치 및 정책 가져오기/내보내기를 연결했다. GUI가 가져온 값을 조용히 바꾸지 않으며 지원하지 않는 네이티브 입력 범위는 명시적으로 거부한다.
- 이 보완은 기존 엔진 계약의 누락 연결 수정이며 새 통계 기능은 추가하지 않는다. 입력 왕복 회귀 검사를 추가하고 최종 패키지를 다시 검증한다.

## Native specialized-analysis verification
- Windows에는 OS IANA 시간대 DB가 없는 경우가 있으므로 기존 기간창/집계/추세 API가 사용하는 `tzdata`를 명시적 런타임 의존성과 동결 리소스로 포함했다. OS DB를 비운 상태의 시간대 검사도 추가했다.
- 설치 EXE 수용 시나리오를 모든 활성 실행 모드로 확장했다. GUI 파일/설정 가져오기 → 기간창·집계·결측·소표본·scan·추세·조건부 확률·영향·순위·다중검정의 실제 작업 프로세스 결과까지 확인한다. 통계는 기존 엔진만 계산한다.

- Holdout 상세에 원장 기록의 검증 지지 여부와 코어 불확실성 결과를 표시했다. 프로젝트 재개 시 과거 원장 검사를 현재 검사로 표시하지 않고 `not_rechecked_since_open`으로 구분한다.

## Final recovery-race review
- 작업 프로세스가 검증된 정본 저장을 마친 직후 GUI 전달이 취소/중단되는 경합에서, 부모가 완료된 DB 참조를 실패 상태로 덮어쓸 수 있는 경로를 수정했다.
- 저장 완료된 정본은 보존하고 이력에서 열도록 안내하며, 저장 전 취소는 계속 취소 상태로 남긴다. 실제 코어 정본으로 두 상태를 검사한다. Windows 경로 구분자/대소문자 차이는 Path 정규화로 처리한다.
