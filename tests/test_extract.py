"""
test_extract.py – Unit tests for the extract layer.
"""

import os
import pytest
import pandas as pd
from etl.extract import extract_csv, extract_all_csvs


@pytest.fixture
def sample_csv(tmp_path):
    """Write a small CSV to a temp directory and return its path."""
    df = pd.DataFrame({
        "order_id":      ["ORD001", "ORD002"],
        "order_date":    ["2024-01-01", "2024-01-02"],
        "customer_id":   ["C1", "C2"],
        "customer_name": ["Alice", "Bob"],
        "product_id":    ["P1", "P2"],
        "net_revenue":   [100.0, 200.0],
    })
    filepath = tmp_path / "sales.csv"
    df.to_csv(filepath, index=False)
    return str(filepath)


def test_extract_csv_returns_dataframe(sample_csv):
    df = extract_csv(sample_csv)
    assert isinstance(df, pd.DataFrame)
    assert len(df) == 2


def test_extract_csv_file_not_found():
    with pytest.raises(FileNotFoundError):
        extract_csv("nonexistent_file.csv")


def test_extract_csv_empty_file(tmp_path):
    empty = tmp_path / "empty.csv"
    empty.write_text("order_id,order_date\n")  # header only, no data rows
    with pytest.raises(ValueError, match="empty"):
        extract_csv(str(empty))


def test_extract_all_csvs_combines_files(tmp_path):
    for i in range(3):
        df = pd.DataFrame({"order_id": [f"ORD{i}"], "value": [i * 10]})
        (tmp_path / f"file{i}.csv").write_text(df.to_csv(index=False))

    result = extract_all_csvs(str(tmp_path))
    assert len(result) == 3
    assert "source_file" in result.columns


def test_extract_all_csvs_no_files(tmp_path):
    with pytest.raises(FileNotFoundError):
        extract_all_csvs(str(tmp_path))
