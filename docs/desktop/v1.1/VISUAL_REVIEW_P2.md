# P2 visual review

The developer opened the native Qt captures, including all five paired views in
`visual/before` and `visual/after`. Both sets use the same synthetic Simpson
input, Korean, light theme, 1280 × 900 logical pixels and Qt offscreen.
These are source-app captures on Linux, not Windows acceptance or user research.

| View | Observed change / remaining work |
| --- | --- |
| Overview | The first section now shows A 71.25%, B 53.33%, +17.92%p and the strict threshold. Actions precede technical accounting. Mathematical reversal, Claim-flip, validation and causal status remain separate. |
| Evidence | The ID-heavy list is collapsed. Overall and conditional bars share an axis; percentages avoid automatic milli-prefixes. Table/chart selection uses stable source rows. |
| Alternatives | IDs are optional; costs stay within families. Zero-item views explain their scope and link to settings. Exact boundary equality is not promoted to a flip. |
| Coverage | Translated accounting replaces raw manifest keys in the primary view. Canonical details remain available. |
| History | Common headers are translated. Dashboard, meaningful run labels, paging and two-run comparison are scheduled for C52 and C58–C62. This P2 capture is an empty history state. |

A 1024 × 720 capture exposed a clipped chart. Combining the evidence controls into
three rows and bounding chart height made the complete comparison axis visible.
Long tables keep their own horizontal scroll; the page does not scroll horizontally.
Technical detail, secondary states and table rows below the fold remain reachable.

A full-suite run exposed a Qt teardown crash. Deferred table-selection callbacks
were replaced with synchronous, signal-blocked model restoration, and redundant
grid reflows were removed. The corrected complete Desktop suite passed: 52 tests, 127.31 seconds.

Privacy regression switches to another canonical run after selecting a sensitive
condition. It checks consent reset, axes, tooltips, accessible descriptions and
clipboard output from the current model. Project changes retain the earlier
clear-state regression. Consent is independent from export permissions.

Subsequent phases still require new input/setup/comparison/report screens, all
languages/themes/DPI states and Windows package captures. This review does not
claim final acceptance of those unfinished phases.

## C47 Excel preview review

The source GUI opened a synthetic XLSX through actual worker inspection and
preview. The developer opened the saved screenshot in visual/excel. Large
vertical gaps were removed, range/type controls are available through named
expanders, and sample scope is shown above the table. Original column names
remain untranslated. The active analysis input is unchanged by inspection or
preview. This is Linux offscreen evidence, not a Windows installation test.
