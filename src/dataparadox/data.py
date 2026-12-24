"""Immutable-byte ingestion and structural profiling using Polars."""

import csv
import io
import os
import re
from datetime import date, datetime
from pathlib import Path

import polars as pl
from pydantic import ConfigDict, Field
from .contracts import Contract
from .identity import byte_fingerprint, fingerprint

ROW_ID = "__dataparadox_source_row__"


class DataError(ValueError):
    pass


class ParseOptions(Contract):
    separator: str = Field(default=",", min_length=1, max_length=1)
    null_values: list[str] = Field(default_factory=lambda: ["NA", "NULL", "null"])
    encoding: str = "utf8"


class DatasetHandle(Contract):
    model_config = ConfigDict(extra="forbid", frozen=True, arbitrary_types_allowed=True)
    frame: pl.DataFrame = Field(exclude=True)
    source_path: Path = Field(exclude=True)
    input_fingerprint: str
    schema_fingerprint: str
    source_format: str
    parse_options: ParseOptions
    source_size_bytes: int

    def verify_source(self) -> None:
        if byte_fingerprint(self.source_path.read_bytes()) != self.input_fingerprint:
            raise DataError("input_changed_since_ingestion")


def load_dataset(path: str | Path, parse_options: ParseOptions | None = None) -> DatasetHandle:
    path = Path(path).resolve(strict=True)
    options = parse_options or ParseOptions()
    if options.encoding != "utf8":
        raise DataError("unsupported_encoding: explicit utf8 required")
    with path.open("rb") as stream:
        before = os.fstat(stream.fileno())
        raw = stream.read()
        after = os.fstat(stream.fileno())
    current = path.stat()
    signature = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)
    if signature(before) != signature(after) or signature(after) != signature(current):
        raise DataError("input_changed_during_ingestion")
    if not raw:
        raise DataError("empty_input")
    suffix = path.suffix.lower()
    try:
        if suffix == ".csv":
            header = next(csv.reader(io.StringIO(raw.decode("utf-8-sig")), delimiter=options.separator))
            if not header or any(not c for c in header) or len(header) != len(set(header)):
                raise DataError("missing_or_duplicate_column_names")
            frame = pl.scan_csv(io.BytesIO(raw), infer_schema=False, separator=options.separator,
                                null_values=options.null_values, encoding="utf8").collect()
        elif suffix == ".parquet":
            frame = pl.scan_parquet(io.BytesIO(raw)).collect()
        else:
            raise DataError("unsupported_format: expected .csv or .parquet")
    except (pl.exceptions.PolarsError, UnicodeError, StopIteration) as exc:
        raise DataError(f"parse_error: {type(exc).__name__}") from exc
    if ROW_ID in frame.columns:
        raise DataError("reserved_source_row_column")
    schema_fp = fingerprint({"columns": [(c, str(t)) for c, t in frame.schema.items()], "parse": options})
    return DatasetHandle(frame=frame.with_row_index(ROW_ID), source_path=path,
                         input_fingerprint=byte_fingerprint(raw), schema_fingerprint=schema_fp,
                         source_format=suffix[1:], parse_options=options, source_size_bytes=len(raw))


def _technical_type(values):
    if not values:
        return "unknown_all_missing"
    values = [str(v) for v in values]
    if all(v.lower() in ("true", "false") for v in values):
        return "boolean"
    if all(re.fullmatch(r"[+-]?\d+", v) for v in values):
        return "integer"
    try:
        from decimal import Decimal
        if all(Decimal(v).is_finite() for v in values):
            return "numeric"
    except Exception:
        pass
    try:
        for v in values:
            datetime.fromisoformat(v)
        return "datetime"
    except ValueError:
        return "string"


def profile_dataset(dataset: DatasetHandle) -> dict:
    frame = dataset.frame.drop(ROW_ID)
    columns = []
    for name in frame.columns:
        series = frame[name]
        nonnull = series.drop_nulls()
        unique = nonnull.n_unique()
        sample = nonnull.head(1000).to_list()
        columns.append({"column": name, "physical_type": str(series.dtype),
                        "technical_type": _technical_type(sample), "type_sample_size": len(sample),
                        "null_count": series.null_count(), "unique_nonnull": unique,
                        "is_constant_candidate": unique <= 1,
                        "is_identifier_candidate": len(nonnull) >= 10 and unique / len(nonnull) >= .98,
                        "semantics_status": "structural"})
    return {"input_fingerprint": dataset.input_fingerprint, "schema_fingerprint": dataset.schema_fingerprint,
            "row_count": frame.height, "column_count": frame.width, "columns": columns,
            "duplicate_row_count": int(frame.is_duplicated().sum()) if frame.width else 0,
            "independence_status": "not_confirmed", "source_format": dataset.source_format,
            "parse_options": dataset.parse_options.model_dump(),
            "warnings": ["Structural types do not confirm metric semantics or independence."]}
