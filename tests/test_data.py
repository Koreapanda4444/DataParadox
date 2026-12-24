from pathlib import Path
import pytest
import polars as pl
from dataparadox.data import DataError, load_dataset, profile_dataset
from dataparadox.identity import byte_fingerprint


def test_csv_preserves_large_integer_bytes_and_nulls(tmp_path):
    path = tmp_path / "data.csv"
    raw = b"x,n,split\n9223372036854775808,18446744073709551616,a\nNA,1,b\n"
    path.write_bytes(raw)
    data = load_dataset(path)
    assert data.input_fingerprint == byte_fingerprint(raw)
    assert data.frame["x"][0] == "9223372036854775808"
    p = profile_dataset(data)
    assert p["columns"][0]["null_count"] == 1
    assert p["columns"][0]["technical_type"] == "integer"
    assert path.read_bytes() == raw
    data.verify_source()
    path.write_bytes(raw + b"1,1,c\n")
    with pytest.raises(DataError, match="input_changed"): data.verify_source()


def test_parquet_real_types(tmp_path):
    path = tmp_path / "data.parquet"
    pl.DataFrame({"x":[1,2,None], "n":[2,3,4]}).write_parquet(path)
    data = load_dataset(path)
    assert data.frame["x"].dtype == pl.Int64
    assert profile_dataset(data)["row_count"] == 3


@pytest.mark.parametrize("raw", [b"", b"x,x\n1,2\n", b",y\n1,2\n", b"x\n\xff\n", b"x,y\n1,2,3\n"])
def test_invalid_csv_is_explicit(tmp_path, raw):
    path = tmp_path / "bad.csv"
    path.write_bytes(raw)
    with pytest.raises(DataError): load_dataset(path)
