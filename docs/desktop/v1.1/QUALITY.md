# Read-only quality checks (C49)

The Quality tab runs in the existing isolated worker. First-row sampling is
explicitly distinguished from full scans. Missing/empty/outer-whitespace counts,
constant/high-cardinality columns, mixed numeric/text conversion counts and
duplicate groups/participating/excess rows describe exactly that scope.

Optional metric checks call the engine's metric gate and row-pair kernel. Zero/zero
uninformative rows remain exclusions, while invalid binomial counts or exposure
are blocking findings. Structural checks never confirm semantics, independence,
inference or causality. Small-group (<5 valid rows) and imbalance (>10:1 or absent
group) warning rules are disclosed; no row is automatically repaired or deleted.

Source-byte verification occurs before and after the check. Cancellation discards
the diagnosis. Findings clear when the input/project changes. Native Korean
1280×900 capture was opened and reviewed; CSV options were restricted to the
source-preview tab to keep quality findings visible.
