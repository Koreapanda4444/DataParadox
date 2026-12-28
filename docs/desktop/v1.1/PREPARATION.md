# Ordered input preparation (C50a)

The worker applies only trim, explicit null strings, strict cast, selected-column
drop and the existing restricted filter AST. Steps retain order and enabled
state. No imputation, deduplication or outlier deletion is performed. Preview
provides full-scope before/after rows/columns, per-step removals/conversion
failures and bounded before/after cell samples. A failed abort-policy cast can
be inspected but cannot be committed; conversion-to-null is a separate explicit
policy. Disabled and reordered recipes have different preview approvals.

Commit reruns the exact source and recipe, verifies the preview fingerprint and
active parent version, writes a new immutable Parquet and uses the existing
atomic input transaction. The parent, original bytes and historical canonical
results are retained. Recipes and parser version are stored on the child input
version; source-to-replay verification follows in C51. Native editing, approval
and input-version restoration are connected in C50b.
