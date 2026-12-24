# DataParadox Desktop user guide

DataParadox Desktop is a local statistical conclusion audit application. Desktop 1.0.0 uses engine 0.1.0, artifact schema 1.7, project schema 1 and worker protocol 1. Existing CLI and Python API remain available.

## Install and begin

Run the Windows x64 setup executable. Installation is per user under `AppData/Local/Programs/DataParadox`; administrator permission is unnecessary. The portable ZIP must be extracted as a whole folder. Keep `_internal` and `DataParadoxWorker.exe` beside `DataParadox.exe`. The included `DataParadoxCLI.exe --help` provides the existing CLI without a separate Python installation. The installer is unsigned; obtain it with its SHA256 from the verified repository CI artifacts. Consult the support matrix for the actual tested OS rather than assuming all Windows editions were tested.

## GUI workflow

1. Create/open a `.dpx` project, or choose the synthetic sample from Home.
2. Load CSV/Parquet. Files are referenced by default; copying requires explicit selection. Review separators, null markers, column types, missingness and denominator capabilities. Preview is read-only, paginated and bounded. Distribution previews sample the first non-null values and are not whole-population estimates.
3. Confirm metric kind, grain, labels, units, A/B comparison, counts/exposures, missingness and weighting. Editing meaning fields clears confirmation. Confirm independence only with external evidence. Configuration validity does not mean the baseline Claim is satisfied or statistically validated.
4. For audit, specify the strict relation, decimal threshold, registered baseline filters, authorized families/split columns and search profile. JSON/YAML and the restricted filter AST are data, not executable expressions.
5. Choose the mode and budgets in Run Center. Candidate counts remain unknown before planning. Work runs in a separate process with cancellation. Partial, cancelled, interrupted and failed runs remain distinct from completion.
6. Inspect baseline, mathematical reversal, Claim-flip, validation, coverage and causal status separately. Evidence links preserve population identities. Exact values and formatted display values have different roles. Private detail opt-in can reveal labels/sparse cells; do not share screenshots.
7. Compare Witness/Near-Miss/Frontier within each cost family. Added split columns and removed support fractions are different units. Distance zero at a strict boundary is not a flip. A best evaluated candidate does not prove a global minimum.
8. Open a canonical result in History, then export a new JSON/HTML/Markdown filename or an audit reproduction ZIP. Existing source/project files are never overwritten.
9. Reopen projects with their `.dpx.data` directories. Source bytes are verified again. Reconnect moved input to the same bytes; changed bytes block replay. Actual recalculation alone can produce `matched`/`differed`; structure validation cannot. `not_run` and `blocked` remain explicit. Historical canonical results are preserved.

The sample gives strict reversal with two Witness items at m=0, no boundary promotion at m=0.05, and strict reversal with zero Witness items/two Near-Miss items at m=0.10.

## Modes, validity and disclosure

Specialized forms expose time windows D05, aggregation D06, trend D09, missingness D10, small samples D11, conditional probability D12, influence D04, ranking D07 and multiple testing D08. D13/D14 are interpretation warnings. Scan uses only published neutral auto_safe meanings and never becomes a preregistered Claim confirmation.

Coverage separates generated, evaluated, ineligible, deferred, budget-skipped, errors and unenumerated space. Full declared-space absence, evaluated-candidate absence, empty space, no eligible candidates, not started and indeterminate are different statuses. Descriptive mathematics, sampling inference and causality are independent; there is no single confidence score.

Local canonical files and reports are private. Audit ZIPs exclude raw input rows but contain sensitive contracts and references. Redacted sharing requires explicit classification/context/status approval and existing engine disclosure checks; blocked exports create no file. Derived summaries omit values/private references and cannot replay. Scan/specialized profiles offer local JSON replay; unsupported sharing/ZIP controls are unavailable.

Holdout tools inspect a ledger by its expected ID, explicitly register an external preregistered protocol and validate only the supported registered baseline Claim on independently verified, unused data. Reuse is blocked. Local checksums cannot authenticate an externally replaced whole history. Holdout results never overwrite exploratory facts.

## Recovery and preferences

Source changes interrupt active work. Check permissions/free space/output location after failures. A project has one writer; unfinished runs recover as interrupted. Save sanitized diagnostics in Settings. Report issues at https://github.com/Koreapanda4444/DataParadox/issues without uploading private input or canonical artifacts.

Ctrl+N creates a project, Ctrl+O opens one and Ctrl+Q exits. Use Tab/Shift+Tab and Space. Korean/English, system/light/dark themes, text size, output folder and budgets persist locally. Contract field names/IDs remain visible for auditability. Settings shows build, version, dependencies and license notices.

Advanced search policy exposes generated candidate limits, denominator gates, support warnings, Top K per family, seed/cache limits, declared standardization weights and policy import/export. Temporal/aggregation baseline filters remain explicit. Selecting registered holdout intent does not grant confirmation. Imported values outside native control ranges are rejected rather than silently rounded.
