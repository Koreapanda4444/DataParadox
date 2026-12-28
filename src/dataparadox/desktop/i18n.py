"""Small explicit bilingual catalog, including statistically distinct result states."""

from PySide6.QtCore import QObject,Signal,QSettings
from PySide6.QtWidgets import QApplication

STRINGS={
 'quality.column':('Column', '열'),
 'quality.missing':('Missing', '결측'),
 'quality.missing_ratio':('Missing fraction', '결측 비율'),
 'quality.empty_strings':('Empty strings', '빈 문자열'),
 'quality.outer_whitespace':('Outer whitespace', '바깥 공백'),
 'quality.unique_nonnull':('Unique values', '고유값'),
 'quality.constant':('Constant', '상수'),
 'quality.high_cardinality':('Many unique values', '고유값 과다'),
 'quality.numeric_conversion_failures':('Non-numeric values', '숫자 변환 불가'),
 'quality.mixed_numeric_text':('Mixed numeric/text', '숫자·문자 혼합'),
 'quality.zero_numeric':('Numeric zero', '숫자 0'),
 'quality.negative_numeric':('Negative numbers', '음수'),

 'quality':('Quality','데이터 품질'),'quality_notice':('Read-only diagnostics. Counts describe the checked scope; no rows are repaired or removed.','읽기 전용 진단입니다. 건수는 검사 범위에 한정되며 행을 자동 보정·삭제하지 않습니다.'),
 'quality_sample':('Check first 10,000 rows','앞부분 10,000행 검사'),'quality_full':('Check all rows','전체 행 검사'),'quality_metric':('Check current metric too','현재 지표도 검사'),
 'quality_scope':('{scope} · {checked:,} / {total:,} rows · duplicate groups {groups:,}, participating rows {rows:,}','{scope} · {checked:,} / {total:,}행 · 중복 그룹 {groups:,}, 해당 행 {rows:,}'),
 'quality.first_rows_sample':('First-row sample','앞부분 표본'),'quality.full':('Full data','전체 데이터'),
 'quality_metric_summary':('Metric: {status} · {reasons}\nGroup warning (<5 valid rows): {small} · imbalance (>10:1 or absent group): {imbalanced}','지표: {status} · {reasons}\n집단 경고 (유효 행 5 미만): {small} · 불균형 (10:1 초과 또는 집단 없음): {imbalanced}'),
 'quality_inference':('Quality eligibility does not validate inference, independence or causality.','품질 적격성은 통계적 검증·독립성·인과성을 확정하지 않습니다.'),
 'quality_no_metric':('Metric not checked. Select a metric in Analysis setup to inspect its actual engine validity rules.','지표 미검사. 분석 설정에서 지표를 지정하면 실제 엔진 유효성 규칙을 검사할 수 있습니다.'),

 'excel_commit':('Approve private input copy','비공개 입력 사본 승인'),
 'excel_copy_consent':('Create a typed Parquet copy under:\n{destination}\nWorkbook size: {size} bytes (output size varies). The full selected range will be validated. The copy may contain sensitive data and remains on this device. The original workbook stays unchanged. Metric semantics and independence must be confirmed again. Continue?', '다음 위치에 자료형이 지정된 Parquet 사본을 만듭니다.\n{destination}\n통합 문서 크기: {size} 바이트 (출력 크기는 달라집니다). 선택 범위 전체를 검사합니다. 사본에 민감정보가 포함될 수 있으며 이 기기에 보관됩니다. 원본은 유지되고 지표 의미·독립성은 다시 확인해야 합니다. 계속할까요?'),
 'input_saved_delivery_interrupted':('Input saved; reopening after interrupted delivery.','입력 저장 완료 · 전달 중단 후 다시 여는 중입니다.'),
 'nav.home':('Projects','프로젝트'),'nav.data':('Data workspace','데이터 작업공간'),
 'nav.setup':('Analysis setup','분석 설정'),'nav.run':('Run center','실행 센터'),
 'nav.overview':('Results overview','결과 요약'),'nav.evidence':('Evidence explorer','근거 탐색'),
 'nav.alternatives':('Alternatives','대안 비교'),'nav.coverage':('Coverage & validity','탐색 범위·타당성'),
 'nav.history':('History & reports','이력·보고서'),'nav.settings':('Settings & help','설정·도움말'),
 'ready':('Ready · Local processing','준비됨 · 로컬 처리'),'tagline':('Local statistical conclusion audit','로컬 통계적 결론 감사'),
 'empty':('Open a project to begin.','프로젝트를 열어 시작하세요.'),'file':('File','파일'),'help':('Help','도움말'),
 'exit':('Exit','종료'),'about':('About','프로그램 정보'),'new_project':('New project','새 프로젝트'),
 'open_project':('Open project','프로젝트 열기'),'sample':('Open sample project','샘플 프로젝트 열기'),
 'recent':('Recent projects','최근 프로젝트'),'project_name':('Project name','프로젝트 이름'),
 'project_location':('Project file','프로젝트 파일'),'source':('Source data','원본 데이터'),
 'connected':('Connected and verified','연결·지문 확인됨'),'stale':('Source changed; revalidation required','원본 변경됨 · 다시 확인 필요'),
 'missing':('Source unavailable','원본 연결 불가'),'reconnect':('Reconnect source','원본 다시 연결'),
 'open_data':('Load CSV / Parquet','CSV / Parquet 불러오기'),'copy_source':('Create an explicit source copy','원본 사본 만들기'),
 'reference_only':('Source is referenced, not copied.','원본은 복사하지 않고 참조합니다.'),
 'separator':('CSV separator','CSV 구분자'),'null_values':('Null markers (comma separated)','결측 표시값 (쉼표 구분)'),
 'apply':('Apply','적용'),'save':('Save','저장'),'cancel':('Cancel','취소'),'close':('Close','닫기'),
 'refresh':('Refresh','새로고침'),'previous':('Previous page','이전 페이지'),'next':('Next page','다음 페이지'),
 'profile':('Data profile','데이터 프로파일'),'capabilities':('Metric capabilities','지표 지원 범위'),
 'page_size':('Rows per page','페이지 행 수'),'sort':('Sort column','정렬 열'),'filter':('Filter','필터'),
 'ascending':('Ascending','오름차순'),'descending':('Descending','내림차순'),'none':('None','없음'),
 'row_count':('Rows','행 수'),'column_count':('Columns','열 수'),'physical_type':('Physical type','물리 자료형'),'technical_type':('Structural type','구조 추론 타입'),
 'null_count':('Missing values','결측 수'),'unique_count':('Unique non-null values','결측 제외 고유값'),'distribution':('Distribution preview','분포 미리보기'),
 'sample_notice':('First non-null values are sampled for this preview; semantics remain unconfirmed.','앞부분의 결측 제외 값으로 분포를 미리 봅니다. 분석 의미는 미확정입니다.'),
 'column':('Column','열'),'operator':('Operator','연산자'),'value':('Value','값'),'add_filter':('Add filter','조건 추가'),
 'remove':('Remove','제거'),'mode':('Analysis mode','분석 모드'),'metric':('Metric','지표'),'claim':('Claim','주장'),
 'kind':('Metric kind','지표 종류'),'grain':('Observation grain','관측 단위'),'unit':('Unit','단위'),
 'kind.binomial_rate':('Binomial rate','이항 비율'),'kind.arithmetic_mean':('Arithmetic mean','산술평균'),'kind.count_rate':('Count per exposure','사건/노출률'),
 'grain.individual':('Individual observation','개별 관측'),'grain.event':('Event row','사건 행'),'grain.aggregated':('Aggregated counts or sums','집계 count/합계'),'grain.longitudinal':('Repeated / longitudinal','반복·종단 관측'),
 'metric_id':('Metric ID','지표 ID'),'comparison_column':('Comparison column','비교 열'),
 'level_a':('Comparison level A','비교 수준 A'),'level_b':('Comparison level B','비교 수준 B'),
 'numerator':('Numerator','분자'),'denominator':('Denominator','분모'),'target':('Outcome column','결과 열'),
 'positive_label':('Positive / value-1 label','양성 / 값 1 라벨'),'negative_label':('Negative / value-0 label','음성 / 값 0 라벨'),
 'value_column':('Numeric value column','수치값 열'),'value_sum':('Value sum','수치 합계'),
 'observation_count':('Observation count','유효 관측 개수'),'sum_of_squares':('Sum of squares (optional)','제곱합 (선택)'),
 'event_count':('Event count','사건 수'),'count_column':('Count column','건수 열'),'exposure':('Exposure','노출량'),
 'exposure_sum':('Exposure sum','노출량 합계'),'exposure_unit':('Exposure unit','노출 단위'),'observation_period':('Observation period','관측 기간'),
 'entity_id':('Entity ID column','개체 ID 열'),'cluster_id':('Cluster ID column','군집 ID 열'),'time_column':('Time column','시간 열'),
 'frequency_weight':('Frequency weight','빈도 가중치'),'sample_weight':('Design weight','설계 가중치'),
 'missing_policy':('Metric missingness policy','지표 결측 정책'),'missing_split_policy':('Split missingness policy','분할 결측 정책'),
 'confirm_semantics':('I confirm grain, labels, denominators, units and weight meanings.','관측 단위·라벨·분모·단위·가중치 의미를 확인했습니다.'),
 'confirm_independence':('Independence is externally confirmed (not inferred).','독립성이 외부에서 확인되었습니다 (자동 추론 아님).'),
 'import_config':('Import configuration','설정 가져오기'),'export_config':('Export configuration','설정 내보내기'),
 'configuration_valid':('Configuration valid; baseline has not yet been evaluated.','설정 유효 · 기준 결론은 아직 계산하지 않았습니다.'),'add_group':('Add logical group','논리 그룹 추가'),
 'stratify':('Conditional stratification (one column)','조건부 분할 (단일 열)'),'exclude_whole_stratum':('Exclude one whole category','전체 범주 하나 제외'),
 'validate':('Validate configuration','설정 검사'),'relation':('Claim relation','주장 관계'),'minimum_effect':('Strict minimum effect','엄격 효과 임계값'),
 'claim_id':('Claim ID','주장 ID'),'splits':('Authorized split columns','승인된 분할 열'),
 'transformations':('Authorized transformations','승인된 변환'),'search_profile':('Search profile','탐색 프로필'),
 'baseline_filters':('Registered baseline filters','등록 기준 필터'),'start':('Start analysis','분석 시작'),
 'run':('Run','실행'),'budget':('Search budget','탐색 예산'),'candidate_limit':('Candidate attempt limit','후보 평가 횟수 제한'),
 'time_budget':('Time budget (seconds)','시간 예산 (초)'),'category_limit':('Maximum categories per split','분할당 최대 범주'),
 'memory_budget':('Dataframe soft memory budget (MiB)','데이터프레임 소프트 메모리 예산 (MiB)'),
 'unlimited':('Unlimited','제한 없음'),'progress_unknown':('Total size unknown; percentage unavailable.','전체 크기 미상 · 백분율을 표시하지 않습니다.'),
 'jobs':('Task events','작업 이벤트'),'baseline':('Registered baseline','등록 기준'),
 'math_status':('Mathematical reversal','수학적 역전'),'claim_flip':('Claim-flip','주장 임계 역전'),
 'validation':('Statistical validation','통계적 검증'),'causality':('Causal status','인과 상태'),
 'finding_count':('Finding objects','발견 객체 수'),'candidate_count':('Generated candidates','생성 후보 수'),
 'executed_count':('Successfully evaluated candidates','평가 완료 후보 수'),'witness_count':('Witness items','Witness 사례 수'),
 'evidence':('Evidence','근거'),'candidates':('Candidates','후보'),'subgroups':('Conditional comparisons','조건부 비교'),
 'contributions':('Within / composition contributions','집단 내 / 구성비 기여'),'frames':('Population frames','모집단 프레임'),
 'exact':('Exact value','정확값'),'display':('Display value','표시값'),'support':('Valid support','유효 지원량'),
 'witnesses':('Minimal Witness','최소 Witness'),'near_miss':('Near-Miss','근접 사례'),'frontier':('Flip Frontier','역전 Frontier'),
 'family':('Transformation family','변환 계열'),'all_families':('All families (separate units)','전체 계열 (단위 구분)'),
 'show_sensitive':('Show private local details','로컬 민감 상세 표시'),'sensitive_notice':('Private labels and sparse cells may identify people. Do not share screenshots.','범주 라벨·희소 셀은 개인을 식별할 수 있습니다. 화면을 공유하지 마세요.'),
 'coverage':('Search coverage','탐색 범위'),'limits':('Validity and limitations','타당성·한계'),
 'reproduce':('Recalculate and compare','재계산·비교'),'open_run':('Open selected run','선택 실행 열기'),
 'export_json':('Export local JSON','로컬 JSON 내보내기'),'export_html':('Export local HTML','로컬 HTML 내보내기'),
 'export_markdown':('Export local Markdown','로컬 Markdown 내보내기'),'export_bundle':('Export private replay bundle','비공개 재현 번들 내보내기'),
 'external_index':('External candidate index','외부 후보 인덱스'),'share':('Create redacted shared summary','공유용 비식별 요약 생성'),
 'share_confirm':('I explicitly request sharing and have reviewed the disclosure context.','공유를 명시 요청하며 공개 문맥을 검토했습니다.'),
 'share_classification':('Disclosure classification','공개 분류'),'replay_bundle':('Reproduce bundle','번들 재현'),
 'language':('Language','언어'),'theme':('Theme','테마'),'system':('System','시스템'),'light':('Light','밝게'),'dark':('Dark','어둡게'),
 'font_scale':('Text scale','텍스트 크기'),'output_directory':('Default output folder','기본 출력 폴더'),
 'browse':('Browse…','찾아보기…'),'export_log':('Export sanitized diagnostic log','민감정보 제거 진단 로그 내보내기'),
 'guide':('User guide','사용자 가이드'),'licenses':('Third-party notices','외부 의존성 고지'),
 'error':('Action could not be completed','작업을 완료할 수 없습니다'),'confirm_required':('Explicit semantic confirmation is required.','분석 의미를 명시적으로 확인해야 합니다.'),
 'no_source':('Load and verify source data first.','원본 데이터를 먼저 불러오고 확인하세요.'),
 'no_project':('Create or open a project first.','프로젝트를 먼저 생성하거나 여세요.'),
 'no_result':('No validated result is open.','검증된 결과가 열려 있지 않습니다.'),
 'confirm_exit':('A task is running. Cancel it before closing?','작업이 실행 중입니다. 취소하고 종료할까요?'),
 'local_private':('PRIVATE LOCAL OUTPUT','비공개 로컬 결과'),'auto_safe':('Neutral auto-safe scan','중립 auto_safe 탐색'),
 'advanced':('Specialized diagnostics','전용 진단'),'windows':('Declared time windows','명시 기간창'),
 'time_zone':('Input time zone','입력 시간대'),'baseline_start':('Baseline start','기준 시작'),
 'baseline_end':('Baseline end (exclusive)','기준 끝 (배타)'),
 'minimum_days':('Minimum window days','최소 기간 일수'),'minimum_support':('Minimum support','최소 지원량'),
 'x_column':('X column','X 열'),'y_column':('Y column','Y 열'),'regular_time':('Require regular time grid','정규 시간 간격 요구'),
 'add_window':('Add window','기간창 추가'),'scenario':('Scenario','시나리오'),'complete_case':('Complete-case columns','완전 관측 열'),
 'event_a':('Event A','사건 A'),'event_b':('Event B','사건 B'),'definition':('Definition','의미 정의'),
 'count_optional':('Joint count column (optional)','공동 count 열 (선택)'),
}

STRINGS.update({
 'mode.audit':('Claim audit', '주장 감사'),
 'mode.scan':('Exploratory scan', '탐색적 scan'),
 'mode.time_windows':('D05 time windows', 'D05 기간창'),
 'mode.aggregation':('D06 aggregation grains', 'D06 집계 단위'),
 'mode.trend':('D09 trend correlation', 'D09 추세 상관'),
 'mode.missingness':('D10 missingness/selection', 'D10 결측·선택'),
 'mode.small_sample':('D11 small samples', 'D11 소표본'),
 'mode.conditional':('D12 conditional probability', 'D12 조건부 확률'),
 'mode.influence':('D04 influence', 'D04 영향 진단'),
 'mode.ranking':('D07 rank scenarios', 'D07 순위 시나리오'),
 'mode.multiple_testing':('D08 test family adjustment', 'D08 검정 가족 보정'),
})

STATES={
 'baseline_supported_descriptively':('Baseline supported descriptively','기준 주장 성립 (기술적)'),
 'contradicted_at_baseline':('Opposite claim supported at baseline','기준부터 반대 주장 성립'),
 'not_satisfied_at_baseline':('Baseline threshold not satisfied','기준 임계 미충족'),
 'numerically_indeterminate_at_baseline':('Baseline numerically indeterminate','기준 수치 판정 불확실'),
 'strict_simpson_reversal':('Strict mathematical Simpson reversal','엄격한 수학적 심슨 역전'),
 'partial_reversal':('Partial mathematical reversal','부분적 수학적 역전'),
 'no_reversal':('No mathematical reversal observed','수학적 역전 미관측'),
 'mean_difference_reversal':('Mean difference reversal','평균 차이 역전'),
 'not_computable':('Not computable','계산 불능'),'not_validated':('Statistical validation not performed','통계적 검증 미실시'),
 'blocked_missing_design':('Blocked: validation design missing','보류: 검증 설계 부족'),
 'confirmed_on_holdout':('Confirmed on eligible holdout','적격 holdout에서 확인'),
 'not_established':('Causality not established','인과 미확증'),'not_evaluated':('Not evaluated','미평가'),
 'no_flip_within_declared_space':('No valid Claim-flip in the fully evaluated declared space','선언 공간 전체에서 유효 주장 역전 없음'),
 'no_flip_in_evaluated_candidates':('No Claim-flip in evaluated candidates; search incomplete','평가한 후보에서 미발견 · 탐색 불완전'),
 'empty_declared_space':('Declared candidate space is empty','선언 후보 공간이 비어 있음'),
 'no_eligible_candidates':('No eligible candidates under the declared constraints','선언 제약 아래 적격 후보 없음'),
 'not_started':('Search not started','탐색 미시작'),'indeterminate':('Insufficient evaluation for a conclusion','평가 부족으로 판정 보류'),
 'observed_with_full_coverage':('Claim-flip observed with full declared coverage','선언 공간 전체 평가 · 주장 역전 관측'),
 'observed_in_evaluated_candidates':('Claim-flip observed; search incomplete','평가한 후보에서 주장 역전 관측 · 탐색 불완전'),
 'boundary_not_flipped':('At strict threshold; not flipped','엄격 임계 경계 · 역전 아님'),
 'proven_within_declared_space':('Minimum proven only within the declared family space','선언한 계열 공간 안에서만 최소성 입증'),
 'best_found_in_evaluated_candidates':('Best evaluated case; no global minimum proof','평가한 후보 내 최선 · 전공간 최소성 미보증'),
 'not_applicable_no_flip':('No valid flip; minimum not applicable','유효 역전 없음 · 최소성 해당 없음'),
 'completed':('Completed','완료'),'partial':('Partial completion','부분 완료'),'failed':('Failed','실패'),
 'running':('Running','실행 중'),'cancelled':('Cancelled','취소됨'),'interrupted':('Interrupted','중단됨'),
 'cancel_requested':('Cancellation requested','취소 요청됨'),'blocked':('Blocked','차단/보류'),
 'matched':('Actually recalculated and matched','실제 재계산 일치'),'differed':('Recalculated with differences','실제 재계산 불일치'),
 'not_run':('Recalculation not run','재계산 미실시'),'same':('Same verified population','동일한 검증 모집단'),
 'changed':('Population changed','모집단 변경'),'deferred':('Deferred','보류'),'ineligible':('Ineligible','부적격'),
 'budget_not_evaluated':('Not evaluated due to budget','예산으로 미평가'),'execution_error':('Evaluation error','평가 오류'),
 'finding':('Finding in candidate','발견 있는 후보'),'no_finding':('Evaluated with no finding','평가 완료 · 발견 없음'),
 'not_applicable_scan':('Exploratory scan; no registered claim','탐색적 scan · 사전 등록 주장 없음'),
 'needs_confirmation':('Meaning requires confirmation','의미 확인 필요'),'redacted_nonreplayable':('Redacted derived output; not replayable','비식별 파생 결과 · 재현 불가'),
 'not_applicable':('Not applicable','해당 없음'),'observed_exact':('Exact descriptive observation','정확한 기술적 관측'),
 'descriptive_only':('Descriptive only','기술적 분석만'),'sampling_inference':('Sampling inference','표본 추론'),
 'exploratory_adjusted':('Exploratory multiplicity-adjusted','탐색적 다중검정 보정'),
 'skipped_baseline_not_supported':('Skipped because baseline is unsupported','기준 미성립으로 탐색 생략'),
 'completed_empty_universe':('Completed: declared space empty','완료: 선언 공간이 비어 있음'),
 'complete_within_declared_space':('Complete only within declared space','선언 공간 안에서만 완전'),
 'evaluated_candidates_only':('Evaluated candidates only','평가한 후보에 한함'),
}
for code,pair in STATES.items():STRINGS['state.'+code]=pair


class Preferences(QObject):
    changed=Signal()
    def __init__(self,settings=None):
        super().__init__();self.settings=settings or QSettings('DataParadox','Desktop')
        self.language=self.settings.value('language','ko');self.theme=self.settings.value('theme','system')
        self.scale=float(self.settings.value('text_scale',1.0))

    def text(self,key,**values):
        pair=STRINGS.get(key,(key,key));return pair[0 if self.language=='en' else 1].format(**values)

    def state(self,code):
        if code is True:return 'Yes' if self.language=='en' else '예'
        if code is False:return 'No' if self.language=='en' else '아니요'
        if code is None:return '—'
        return self.text('state.'+str(code)) if 'state.'+str(code) in STRINGS else str(code)

    def update(self,*,language=None,theme=None,scale=None):
        focus=QApplication.focusWidget() if QApplication.instance() else None
        selection=(focus.cursorPosition(),focus.selectionStart(),len(focus.selectedText())) if focus and hasattr(focus,'cursorPosition') and hasattr(focus,'selectedText') else None
        if language is not None:
            if language not in ('ko','en'):raise ValueError('unsupported_language')
            self.language=language;self.settings.setValue('language',language)
        if theme is not None:
            if theme not in ('system','light','dark'):raise ValueError('unsupported_theme')
            self.theme=theme;self.settings.setValue('theme',theme)
        if scale is not None:
            self.scale=max(.85,min(1.5,float(scale)));self.settings.setValue('text_scale',self.scale)
        self.settings.sync();self.apply();self.changed.emit()
        if focus:
            import shiboken6
            if shiboken6.isValid(focus):
                focus.setFocus()
                if selection:
                    cursor,start,length=selection
                    if start>=0:focus.setSelection(start,length)
                    else:focus.setCursorPosition(cursor)

    def apply(self):
        from .theme import apply_theme
        if QApplication.instance():apply_theme(QApplication.instance(),self.theme,self.scale)

STRINGS.update({'holdout_notice': ('Inference and causality are separate from search. The local checksum ledger cannot authenticate an externally replaced history. Confirmation applies only to a preregistered baseline Claim; reuse is blocked.', '표본추론·인과관계는 탐색 결과와 별개입니다. 원장은 로컬 체크섬 체인으로, 외부 교체의 진위를 보증하지 않습니다. 확인은 사전 등록된 기준 Claim에만 적용되며 재사용은 차단됩니다.'), 'open_ledger': ('Choose ledger', '원장 선택'), 'inspect_ledger': ('Inspect ledger', '원장 검사'), 'new_ledger': ('New ledger', '새 원장'), 'holdout_confirm': ('Validate registered holdout', '등록된 Holdout 검증'), 'registered_protocol': ('Choose preregistered protocol', '사전 등록된 검증 프로토콜 선택'), 'holdout_data': ('Choose independent holdout data', '독립 Holdout 데이터 선택'), 'register_protocol': ('Register protocol before access', '접근 전 프로토콜 등록')})

STRINGS.update({'history_notice':('Canonical validation and actual replay are separate. Source changes block replay; historical results remain private, immutable records.','정본 검증과 실제 재계산은 별개입니다. 원본 변경은 재현을 차단하며 이전 결과는 로컬 기록으로 유지됩니다.'),'open_run':('Open selected result','선택한 결과 열기'),'refresh':('Refresh','새로고침'),'reproduce':('Recalculate selected run','선택한 실행 재계산')})

STRINGS.update({
'export':('Export report / bundle','보고서 / 번들 내보내기'),'share_redacted':('Reviewed redacted summary','검토된 비식별 요약'),
'private_export_notice':('This is a private local report or canonical replay file. It can contain sensitive contracts, labels and fingerprints. It is not a public-safe file. Continue? Existing files cannot be overwritten.','로컬 비공개 보고서·재현 파일입니다. 민감한 계약·라벨·지문이 포함될 수 있으며 공개 안전 파일이 아닙니다. 계속하시겠습니까? 기존 파일은 덮어쓰지 않습니다.'),
'share_export_notice':('Only the existing engine disclosure guard can approve this derived summary. It is nonreplayable and omits values and private references. Continue with the declared review?','기존 엔진의 노출 가드가 승인한 파생 요약만 출력합니다. 재현할 수 없으며 수치와 비공개 참조는 생략됩니다. 선언한 검토 조건으로 진행하시겠습니까?'),
'open_before_export':('Open the selected canonical result before exporting.','내보내기 전에 선택한 정본 결과를 여세요.'),'disclosure_review':('I reviewed the disclosure context','노출 맥락 검토 완료'),'derived_review':('I approve disclosure of derived statuses','파생 상태 공개 승인'),'unknown':('Unknown','미확인'),'synthetic':('Synthetic data','합성 데이터'),'reviewed_aggregate':('Reviewed aggregates','검토된 집계'),'external_index':('External candidate index in private ZIP','비공개 ZIP에 외부 후보 인덱스 사용'),'bundle_replay':('Recalculate private bundle','비공개 번들 재계산')})

STRINGS['preflight_notice']=('The declared space depends on the confirmed metric, claim, filters and category limits. Exact counts are unknown until core planning. Large budgets can increase runtime and memory; the worker remains cancellable.','선언 공간은 확정한 지표·주장·필터·범주 제한에 따라 달라집니다. 정확한 후보 수는 엔진 계획 단계 전까지 미상입니다. 큰 예산은 실행 시간·메모리를 늘릴 수 있으며 작업은 취소할 수 있습니다.')

STRINGS.update({
 'input_timezone':('Input time zone','입력 시간대'),'baseline_end_exclusive':('Baseline end (exclusive)','기준 끝 (배타)'),
 'minimum_window_days':('Minimum window length in days','최소 기간창 길이 (일)'),
 'minimum_observations':('Minimum observations','최소 관측 수'),'require_regular_time':('Require regular time intervals','정규 시간 간격 요구'),
 'correlation_reduction_threshold':('Correlation reduction threshold','상관 감소 임계값'),'missing_time_policy':('Missing timestamp policy','결측 시간 정책'),
 'split_column':('Split column','분할 열'),'warning_below':('Warn below support','지원량 경고 기준'),
 'event_a_column':('Event A column','사건 A 열'),'event_b_column':('Event B column','사건 B 열'),
 'event_a_positive_label':('Event A positive label','사건 A 양성 라벨'),'event_a_negative_label':('Event A negative label','사건 A 음성 라벨'),
 'event_b_positive_label':('Event B positive label','사건 B 양성 라벨'),'event_b_negative_label':('Event B negative label','사건 B 음성 라벨'),
 'event_a_definition':('Event A definition','사건 A 정의'),'event_b_definition':('Event B definition','사건 B 정의'),
 'observation_unit':('Observation unit','관측 단위'),'semantics_confirmed':('Event meanings explicitly confirmed','사건 의미 명시 확인'),
 'post_hoc':('Scenarios selected after viewing results','결과 관측 후 선택한 시나리오'),'method':('Correction method','보정 방법'),
 'predeclared':('Test family was declared before inspection','검토 전 검정 계열을 선언함'),
 'numeric_absolute_tolerance':('Absolute numeric tolerance','수치 절대 허용오차'),'numeric_relative_tolerance':('Relative numeric tolerance','수치 상대 허용오차'),
 'defer_missing':('Defer ambiguous missingness','모호한 결측은 보류'),'exclude_accounted':('Exclude with explicit accounting','회계를 보존하며 제외'),
 'reference_pending':('Source referenced; verification on open','원본 참조 · 열 때 지문 재검증'),
 'finding_candidate_count':('Candidates with findings','발견 있는 후보 수'),
})
for code,pair in {
 'created':('Starting worker','작업 프로세스 시작'),'loading':('Loading source','원본 읽기'),'profiling':('Profiling data','데이터 프로파일링'),
 'planning':('Planning candidate space','후보 공간 계획'),'baseline':('Evaluating baseline','기준 결론 평가'),'evaluating':('Evaluating candidates','후보 평가'),
 'validating':('Validating canonical result','정본 검증'),'exporting':('Exporting report','보고서 출력'),'reproducing':('Recalculating result','결과 재계산'),
 'project':('Opening project metadata','프로젝트 열기'),'done':('Task ended','작업 종료'),'cancelling':('Cancelling task','작업 취소 중'),
}.items():STRINGS['phase.'+code]=pair

STRINGS.update({'advanced_policy':('Advanced search policy','고급 탐색 정책'),'max_candidates_generated':('Generated candidate limit (blank: unlimited)','후보 생성 제한 (공백: 무제한)'),
'min_denominator_for_computation':('Minimum computational denominator','계산 가능한 최소 분모'),'subgroup_warning_denominator_below':('Subgroup denominator warning threshold','하위집단 분모 경고 기준'),
 'top_k_per_family':('Top K per transformation family','변환 계열별 Top K'),'random_seed':('Random seed','난수 시드'),'cache_max_bytes':('Aggregate cache limit in bytes','집계 캐시 제한 (바이트)'),
 'reference_weights':('Declared standardization reference weights','선언한 표준화 참조 가중치'),'exploratory_only':('Exploratory only','탐색적 분석만'),'registered_holdout':('Registered holdout protocol (not confirmation)','등록 Holdout 프로토콜 (검증 완료 아님)'),
 'holdout_protocol_mode':('Validation protocol intent','검증 프로토콜 의도')})

STRINGS['canonical_preserved']=('Result delivery was interrupted after a validated canonical result was saved. Open it from History.','결과 전달이 중단됐지만 검증된 정본은 이미 저장됐습니다. 이력에서 열 수 있습니다.')
STRINGS['state.not_rechecked_since_open']=('Ledger not rechecked since opening; previous result only','프로젝트를 연 뒤 원장 미재검사 · 과거 결과')

# Public labels are distinct from canonical keys, which stay in technical details.
STRINGS.update({
 'navigation':('Show or collapse navigation','탐색 메뉴 펼치기·접기'),
 'field':('Field','항목'),'type':('Type','유형'),'id':('Identifier','식별자'),
 'candidate_id':('Candidate','후보'),'evidence_id':('Evidence','근거'),
 'phenomenon_id':('Finding','발견'),'witness_id':('Witness','주장 역전 사례'),
 'effect_delta':('Difference','차이'),'effect_exact':('Exact difference','정확한 차이'),
 'boundary_distance':('Distance to strict threshold','엄격 기준까지 거리'),
 'transform_family':('Transformation','변환 계열'),'terminal_status':('Evaluation status','평가 상태'),
 'claim_status':('Claim status','주장 판정'),'math_reversal_status':('Mathematical reversal','수학적 역전'),
 'validation_status':('Statistical validation','통계적 검증'),'source_status':('Source connection','원본 연결'),
 'started_at':('Started','시작 시각'),'finished_at':('Finished','완료 시각'),
 'reproduction_status':('Recalculation','재계산'),'mode':('Analysis','분석'),
 'status':('Status','상태'),'reason':('Reason','사유'),
 'support':('Support','지원량'),'cost':('Cost within family','계열 내 비용'),
 'proportion':('proportion','비율'),'audit':('Claim audit','주장 감사'),'scan':('Compatible metric scan','호환 지표 탐색'),
})
for _code,_pair in {
 'not_run':('Not run','미실시'),'running':('Running','실행 중'),'failed':('Failed','실패'),
 'cancelled':('Cancelled','취소됨'),'interrupted':('Interrupted','중단됨'),
 'partial':('Partial results','부분 결과'),'completed':('Completed','완료'),
 'matched':('Recalculation matched','재계산 일치'),'differed':('Recalculation differed','재계산 불일치'),
 'blocked':('Blocked; inspect the reason','차단됨 · 사유 확인 필요'),
 'eligible':('Eligible','평가 가능'),'ineligible':('Ineligible','평가 부적격'),
 'deferred':('Deferred','판단 보류'),'budget_not_evaluated':('Not evaluated within budget','예산 내 미평가'),
 'execution_error':('Evaluation failed','평가 오류'),
 'proportion':('proportion','비율'),'audit':('Claim audit','주장 감사'),
 'A_gt_B':('A is greater than B','A가 B보다 큼'),'A_lt_B':('A is less than B','A가 B보다 작음'),
 'stratify':('Stratification','조건부 분할'),'exclude_whole_stratum':('Exclude one category','범주 하나 제외'),
}.items():STRINGS['state.'+_code]=_pair

STRINGS.update({'rates':('A/B values','A/B 지표값'),'difference':('A − B difference','A − B 차이'),
 'overall':('Overall','전체'),'stratum':('Condition','조건'),'exact':('Exact value','정확값'),
 'search_groups':('Search conditions','조건 검색'),'select_chart':('Select a bar or a table row to inspect exact values and support.','막대 또는 표 행을 선택하면 정확값과 분모를 확인합니다.')})

STRINGS.update({'technical_evidence':('Evidence list and technical references','근거 목록·기술 참조'),
 'frame':('Frame','분석 프레임'),'population':('Population','모집단'),'registered_baseline':('Registered baseline','등록 기준'),
 'candidate_reference':('Candidate reference','후보 참조'),'transformed':('Transformed','변환 후'),
 'same_population':('Same population','등록 기준과 동일'),'changed_population':('Changed population','등록 기준과 다름'),
 'unknown_population':('Population identity unknown','모집단 일치 여부 미상'),'share':('Share','구성비'),
 'within':('Within-group contribution','집단 내 기여'),'composition':('Composition contribution','구성비 기여'),
 'arithmetic_not_causal':('Arithmetic decomposition; not a causal explanation.','산술적 분해이며 인과적 설명이 아닙니다.'),
 'no_verified_decomposition':('No verified decomposition is available for this population.','이 모집단에서 검증된 분해 근거가 없어 기여 설명을 제공하지 않습니다.')})

STRINGS.update({'review_threshold':('Review threshold and allowed transformations','임계값·허용 변환 확인'),
 'items_count':('{count} items in this view','이 보기 {count}건'),
 'strict_boundary_notice':('Zero distance is equality, not a strict flip. Positive distance still remains.','거리 0은 경계 일치이며 엄격한 역전이 아닙니다. 양수 거리는 아직 남은 차이입니다.'),
 'empty_flip_notice':('No items in this view. Inspect search coverage before interpreting absence.','이 보기에는 사례가 없습니다. 부재를 해석하기 전에 탐색 범위를 확인하세요.'),
 'cost_family_notice':('Costs are compared only within the same transformation family.','비용은 같은 변환 계열 안에서만 비교합니다.'),
 'additional_split_column_count':('Additional split columns','추가 분할 열 수'),
 'family':('Transformation family','변환 계열'),'minimality':('Minimality scope','최소성 범위'),'space':('Declared space','선언 공간'),
 'target':('Condition','조건'),'cost unit':('Cost unit','비용 단위'),'effect':('Effect difference','효과 차이'),
 'distance':('Remaining strict-boundary distance','엄격 기준까지 거리'),'threshold status':('Threshold status','임계 판정'),
 'scope':('Evaluated scope','평가 범위'),'support A':('Support A','지원량 A'),'support B':('Support B','지원량 B'),
 'flip type':('Flip type','역전 유형')})

STRINGS.update({'expected_ledger':('Expected ledger identifier','예상 원장 식별자'),
 'ledger_reason_details':('Inspect the ledger reason in technical details','원장 사유는 기술 상세에서 확인'),
 'frames_notice':('Population identity is separate from claim status and changed estimands. Unknown identity is not equality.','모집단 일치는 주장 판정·분석 대상량 변경과 별개입니다. 미상은 동일하다는 뜻이 아닙니다.'),
 'universe_size':('Declared universe size','선언 공간 크기'),'candidate_count':('Generated candidates','생성 후보 수'),
 'executed_count':('Evaluated candidates','평가 완료 후보 수'),'finding_count':('Candidates with findings','발견 있는 후보 수'),
 'no_finding_count':('Evaluated without findings','평가 후 발견 없음'),'ineligible_count':('Ineligible','부적격 후보 수'),
 'deferred_count':('Deferred','판단 보류 후보 수'),'budget_not_evaluated_count':('Not evaluated within budget','예산 내 미평가 후보 수'),
 'execution_error_count':('Evaluation errors','평가 오류 수'),'enumeration_complete':('Enumeration completed','후보 열거 완료'),
 'exhaustive_within_declared_space':('Exhaustive only within declared space','선언 공간 내 전수 평가')})

STRINGS.update({'single_split_column':('One split column','단일 분할 열'),'private category':('Private condition','비공개 조건')})

STRINGS.update({'phase.inspecting_workbook':('Inspecting workbook','통합 문서 검사'),
 'phase.preparing':('Preparing an approved analysis input','승인된 분석 입력 준비'),
 'phase.quality':('Checking data quality','데이터 품질 검사'),
 'error.protocol_version_mismatch':('GUI and worker protocols differ. Restore the complete application folder.','GUI와 워커 프로토콜이 다릅니다. 프로그램 폴더 전체를 복원하세요.'),
 'error.project_changed':('The project changed; the previous task response was discarded.','프로젝트가 바뀌어 이전 작업 응답을 반영하지 않았습니다.')})

STRINGS.update({
 'excel':('Excel import','Excel 가져오기'),'automatic':('Automatic','자동'),
 'excel_no_source':('Choose a local .xlsx workbook from Open data.','데이터 불러오기에서 로컬 .xlsx 통합 문서를 선택하세요.'),
 'excel_sheet':('Worksheet','워크시트'),'excel_hidden':('Hidden','숨김'),
 'excel.header_row':('Header row','머리글 행'),'excel.first_data_row':('First data row','첫 데이터 행'),
 'excel.last_row':('Last included row','마지막 포함 행'),'excel.first_column':('First column (1=A)','첫 열 (1=A)'),
 'excel.last_column':('Last included column','마지막 포함 열'),'excel.preview_column_offset':('Preview column offset','미리보기 열 이동'),
 'excel_skip_empty':('Skip entirely empty rows','완전히 빈 행 제외'),
 'excel_columns':('Column names and data types','열 이름·자료형 설정'),
 'excel_confirm_mapping':('I reviewed the positional names and resolved header conflicts.','열 위치별 이름을 확인하고 머리글 충돌을 해결했습니다.'),
 'excel_preview':('Preview selected range','선택 범위 미리보기'),'excel_preview_required':('Options changed. Preview this selection again.','설정이 바뀌었습니다. 선택 범위를 다시 미리 보세요.'),
 'excel_pending':('Workbook preview: {name}. The active analysis input is unchanged.','통합 문서 미리보기: {name} · 활성 분석 입력은 아직 바뀌지 않았습니다.'),
 'excel_position':('Excel position','Excel 열 번호'),'excel_source_header':('Original header','원래 머리글'),
 'excel_analysis_name':('Analysis column name','분석 열 이름'),'excel_sample_type':('Observed sample types','표본 관측 자료형'),
 'excel_target_type':('Target type','목표 자료형'),
 'excel_sample':('Sample: {rows} rows; {shown}/{total} columns shown. Full validation occurs on approval.','표본 {rows}행 · {shown}/{total}열 표시 · 전체 검증은 확정 시 수행합니다.'),
 'excel_mapping_required':('Blank or duplicate headers require explicit positional mapping.','빈 머리글·중복 이름을 열 위치별로 명시적으로 매핑해야 합니다.'),
 'type.string':('Text','문자열'),'type.integer':('Integer','정수'),'type.float':('Real number','실수'),
 'type.boolean':('Boolean','참/거짓'),'type.date':('Date','날짜'),'type.datetime':('Date and time','날짜·시간'),'type.null':('Missing','결측'),
 'excel_warning.empty_row_preview_limit':('Empty-row preview bound reached; narrow the data range.','빈 행 미리보기 한도 도달 · 데이터 시작 범위를 조정하세요.'),
 'excel_warning.leading_zero_display_format':('Numeric display format contains leading zeros; lost digits are not reconstructed.','숫자 표시 서식에 선행 0이 있습니다. 잃은 자릿수를 복원하지 않습니다.'),
 'excel_warning.date_format_normalized':('Dates use the workbook epoch and ISO preview.','통합 문서 날짜 기준을 사용하며 ISO 형식으로 미리 봅니다.'),
 'excel_warning.mixed_column_types':('Mixed types found in the sample; review the target type.','표본에 혼합 자료형이 있습니다. 목표 자료형을 확인하세요.'),
 'excel_warning.merged_cells_present':('Merged cells remain empty outside their anchor; no filling is performed.','병합 셀의 기준 셀 밖은 빈 값으로 유지하며 자동으로 채우지 않습니다.'),
 'excel_warning.workbook_formulas_blocked':('Formula cells block approval; save values or exclude their columns.','수식 셀은 확정을 차단합니다. 값으로 저장하거나 해당 열을 제외하세요.'),
 'excel_warning.workbook_type_conversion_failed':('Excel error cells require correction or exclusion.','Excel 오류 셀을 수정하거나 해당 열을 제외하세요.'),
 'error.workbook_unsupported_format':('Only local .xlsx is supported. Save legacy or macro workbooks as values in .xlsx.','로컬 .xlsx만 지원합니다. 구형·매크로 문서는 값을 보존한 .xlsx로 저장하세요.'),
 'error.workbook_corrupt_or_encrypted':('The workbook is encrypted, corrupt or structurally unsupported. Save an unencrypted .xlsx copy.','암호화·손상 또는 미지원 구조입니다. 암호화하지 않은 .xlsx 사본으로 저장하세요.'),
 'error.workbook_budget_exceeded':('Workbook resource limit reached. Reduce file size, sheets or selected range.','통합 문서 자원 한도에 도달했습니다. 파일 크기·시트·선택 범위를 줄이세요.'),
 'error.workbook_source_changed':('Workbook bytes changed. Inspect the current file again.','통합 문서 바이트가 바뀌었습니다. 현재 파일을 다시 검사하세요.'),
 'error.workbook_formulas_blocked':('Selected formula cells are blocked. Save values or exclude their columns.','선택 범위의 수식 셀은 차단합니다. 값으로 저장하거나 열을 제외하세요.'),
 'error.workbook_header_mapping_required':('Review blank, duplicate or invalid column names.','빈 이름·중복·유효하지 않은 열 이름을 확인하세요.'),
 'error.workbook_sheet_not_found':('Choose an existing worksheet.','실제로 존재하는 워크시트를 선택하세요.'),
 'error.workbook_type_conversion_failed':('A value cannot be converted without loss. Review its type or exclude the column.','손실 없이 변환할 수 없는 값이 있습니다. 자료형을 확인하거나 열을 제외하세요.'),
 'error.preparation_cancelled':('Preparation was cancelled. The previous input remains active.','준비를 취소했습니다. 이전 입력을 유지합니다.')
})

STRINGS.update({'open_data':('Open data','데이터 불러오기'),'no_input_selected':('No analysis input selected','분석 입력을 아직 선택하지 않았습니다.')})

STRINGS.update({'excel_range_options':('Header and range options','머리글·범위 선택'),
 'excel_range_summary':('Header {header}; data rows {first}–{last}; columns {left}–{right}.','머리글 {header}행 · 데이터 {first}–{last}행 · {left}–{right}열'),
 'excel_warning.external_links_not_updated':('External connections exist and are not refreshed.','외부 연결이 있으며 갱신하지 않습니다.'),
 'error.workbook_invalid_selection':('Check the worksheet, header, row/column range and mapping.','시트·머리글·행/열 범위·열 매핑을 확인하세요.'),
 'error.cancelled':('Cancelled. The previous analysis input remains active.','취소했습니다. 이전 분석 입력을 유지합니다.')})

STRINGS['excel_end']=('End','끝')
