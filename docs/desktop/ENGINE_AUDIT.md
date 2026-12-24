# D0 / C01 — 엔진 완료 보고 독립 감사

기준일 2026-12-24. 감사 대상 `Koreapanda4444/DataParadox`, main `0d37a2b43b80046cd518a416a3cfbb7cce033bdc`.
원격 ref·fetch 결과와 로컬 HEAD 일치, 41개 커밋, 미커밋/미추적 변경 없음. 기존 작업을 초기화하지 않았다.
새로 첨부된 엔진 v1.8은 저장소 정본과 바이트 동일하다. Desktop v1.0은 별도 확장 기준으로 보존했다.

## 실제 확인

| 항목 | 증거 | 판정 |
| --- | --- | --- |
| 기존 전체 테스트 | `python -m pytest -q`: 133 passed | 재실행 통과 |
| 원격 CI | run 51584593510, Python 3.12/3.13, test/help/build 성공 | 확인 |
| 7단계 커밋 | 41개 순차 변경, 마지막 `0d37a2b` | 확인 |
| D01/Claim | engine.py·aggregate.py·artifact.py, m0/.05/.10 회귀 | 서로 독립 |
| 입력/프레임 | data.py·population.py·계약/정밀도/결측 검증 | 재사용 |
| Witness/Near-Miss/Pareto/Coverage | engine.py·alternatives.py·manifest.py | 재사용 |
| D02/D03/D04/D07 및 D08 | 기존 엔진·영향/검증/안정성 모듈 | 재사용 |
| D05/D06/D09~12 | 전용 temporal/diagnostics 프로파일·API | GUI에서 전부 접근 필요 |
| D13/14 | interpretation.py의 해석 경고 | 확증 탐지기로 표시 금지 |
| 보고서/공유/재현/원장 | report/sharing/reproduction/bundle/holdout | 재사용 |
| 기존 실측 | 기록된 HEAD의 합성 100k/1m, 제한된 workload | Desktop 실측과 별도 |
| GUI/프로젝트/설치형 프로그램 | 진입점·Qt·프로젝트 DB·프로세스 관리 없음 | 미구현 |
| Windows 설치/실행/제거/업그레이드 | 기존 Ubuntu CI뿐 | 미검증 |

## 완료 주장의 적용 범위

기존 '7단계 완료'는 문서의 로컬 엔진/CLI/Python API/보고서 및 조건부 진단 범위에서 테스트로 뒷받침된다.
설치형 Desktop 완성이나 모든 데이터/모든 운영체제·전문 추론을 지원한다는 뜻은 아니다.
기존 원문에 따른 후속 기능과 제한은 유지한다. 새 GUI에서 이 상태들을 미발견/검증 완료로 바꾸지 않는다.

## 제품화에 필요한 정확한 보완

1. `audit(cancelled=...)`는 있지만 단계별 typed 진행 callback이 없다. 선택적 callback을 추가하되 수학/ID/스키마를 유지한다.
2. `scan`의 취소/진행 전달을 추가하고 GUI 작업은 별도 로컬 프로세스에서 API로 호출한다. stdout 문구를 추측하지 않는다.
3. 기존 loader는 전체 분석을 위해 프레임을 만들므로 GUI 표는 별도 bounded page query로 읽는다. 통계 계산은 복제하지 않는다.
4. RunArtifact·ScanArtifact·전용 프로파일을 단일 desktop service가 검증하고 표시 모델로 제공한다.
5. 원본은 참조하며 프로젝트 DB에는 메타데이터·설정·경로/지문만 저장한다. 정본 결과는 별도 원자 저장한다.
6. Windows는 native CI에서 PyInstaller/Inno Setup 및 설치된 EXE의 GUI 완주·재설치/업그레이드/제거를 실제 검사한다.

수정할 엔진 부족이 확인되면 근거와 회귀 테스트를 해당 Desktop 커밋에 함께 기록한다.
