# Excel input contract

The Desktop extra uses openpyxl 3.1.5 or later in the 3.x series (MIT) with
defusedxml. The engine and CLI do not require these dependencies.

The workbook is opened read-only with formulas preserved as inert text and
external-link preservation disabled. Selected formula cells are blocked rather
than evaluated or silently replaced by cached values. External connections are
reported and never refreshed. Hidden sheets are listed but never selected
automatically. Workbook dimensions are hints, not verified row counts.

Before parsing, the worker makes a private temporary copy, hashes the exact
bytes, validates the ZIP directory and actual expanded stream, and verifies the
current original again before accepting the result. Temporary copies are removed.
No persistent analysis snapshot is made by inspection.

Defaults: 128 MiB input, 256 MiB expanded total, 192 MiB per entry,
32 MiB shared-string XML, 200,000 shared strings, 4,096 entries, 128 sheets,
5,000,000 selected cells, 60 seconds and 512 MiB process peak working memory.
ZIP64/multipart archives are rejected; worksheets use bounded selected columns.
The guard samples current resident/working-set memory and retains the maximum
observed during the operation. It does not use Linux inherited pre-exec
high-water marks. Workers handle one request. The 512 MiB limit is unchanged.

Only local .xlsx is supported. Legacy .xls, macro .xlsm, corrupt/encrypted
containers, XML entity declarations and unsupported structures give an explicit
failure. Source changes, cancellation and resource failures do not activate a
new input. Range/type preview is connected to the native GUI in C47, with positional
header mapping, bounded column pages and sample/full-validation distinctions.
Approved immutable Parquet snapshots follow in C48.

References checked alongside the installed 3.1.5 source:
https://openpyxl.readthedocs.io/en/stable/optimized.html
https://openpyxl.readthedocs.io/en/stable/

Windows frozen parser execution is an acceptance requirement for C71–C72;
source tests alone do not verify packaging.
