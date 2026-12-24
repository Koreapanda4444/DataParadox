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
