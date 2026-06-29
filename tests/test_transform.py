"""
test_transform.py – Unit tests for the transformation layer.
Run with: pytest tests/
"""

import pytest
import pandas as pd
import numpy as np
from etl.transform import transform


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def make_sample_df(**overrides):
    """Return a minimal valid DataFrame for testing."""
    base = {
        "order_id":       ["ORD001", "ORD002"],
        "order_date":     ["2024-01-15", "2024-02-20"],
        "customer_id":    ["CUST001", "CUST002"],
        "customer_name":  ["Alice Johnson", "bob smith"],
        "customer_email": ["alice@email.com", "bob@email.com"],
        "region":         ["North", "south"],
        "product_id":     ["PROD001", "PROD002"],
        "product_name":   ["Wireless Mouse", "office chair"],
        "category":       ["Electronics", "furniture"],
        "quantity":       [2, 1],
        "unit_price":     [29.99, 199.99],
        "discount":       [0.05, 0.10],
        "cost_price":     [12.00, 90.00],
    }
    base.update(overrides)
    return pd.DataFrame(base)


# ---------------------------------------------------------------------------
# Schema validation
# ---------------------------------------------------------------------------

def test_missing_column_raises():
    df = make_sample_df()
    df = df.drop(columns=["order_date"])
    with pytest.raises(ValueError, match="Missing required columns"):
        transform(df)


# ---------------------------------------------------------------------------
# Duplicate handling
# ---------------------------------------------------------------------------

def test_duplicate_order_ids_are_dropped():
    df = make_sample_df(
        order_id=["ORD001", "ORD001"],
    )
    result = transform(df)
    assert len(result) == 1


# ---------------------------------------------------------------------------
# Null handling
# ---------------------------------------------------------------------------

def test_null_order_id_dropped():
    df = make_sample_df(order_id=[None, "ORD002"])
    result = transform(df)
    assert len(result) == 1
    assert "ORD002" in result["order_id"].values


def test_null_discount_filled_with_zero():
    df = make_sample_df(discount=[None, 0.10])
    result = transform(df)
    assert result.iloc[0]["discount"] == 0.0


# ---------------------------------------------------------------------------
# Type casting
# ---------------------------------------------------------------------------

def test_order_date_is_datetime():
    df = make_sample_df()
    result = transform(df)
    assert pd.api.types.is_datetime64_any_dtype(result["order_date"])


def test_quantity_is_integer():
    df = make_sample_df()
    result = transform(df)
    assert result["quantity"].dtype == int


# ---------------------------------------------------------------------------
# Business validation
# ---------------------------------------------------------------------------

def test_zero_quantity_row_is_dropped():
    df = make_sample_df(quantity=[0, 1])
    result = transform(df)
    assert len(result) == 1


def test_invalid_discount_row_dropped():
    df = make_sample_df(discount=[1.5, 0.10])   # 1.5 > 1 → invalid
    result = transform(df)
    assert len(result) == 1


# ---------------------------------------------------------------------------
# Derived columns
# ---------------------------------------------------------------------------

def test_gross_revenue_calculated_correctly():
    df = make_sample_df(quantity=[2], unit_price=[50.0], discount=[0.0],
                        order_id=["ORD001"], order_date=["2024-01-01"],
                        customer_id=["C1"], customer_name=["Test User"],
                        customer_email=["t@t.com"], region=["North"],
                        product_id=["P1"], product_name=["Widget"],
                        category=["Electronics"], cost_price=[20.0])
    result = transform(df)
    assert result.iloc[0]["gross_revenue"] == pytest.approx(100.0)


def test_profit_calculated_correctly():
    # net_revenue = (2 * 50) * (1 - 0.0) = 100; cost = 2 * 20 = 40; profit = 60
    df = make_sample_df(quantity=[2], unit_price=[50.0], discount=[0.0],
                        order_id=["ORD001"], order_date=["2024-01-01"],
                        customer_id=["C1"], customer_name=["Test User"],
                        customer_email=["t@t.com"], region=["North"],
                        product_id=["P1"], product_name=["Widget"],
                        category=["Electronics"], cost_price=[20.0])
    result = transform(df)
    assert result.iloc[0]["profit"] == pytest.approx(60.0)


def test_region_and_category_are_title_cased():
    df = make_sample_df(region=["NORTH", "south"])
    result = transform(df)
    assert list(result["region"]) == ["North", "South"]


def test_date_parts_extracted():
    df = make_sample_df(order_date=["2024-03-15", "2024-07-20"])
    result = transform(df)
    assert result.iloc[0]["order_year"] == 2024
    assert result.iloc[0]["order_month"] == 3
    assert result.iloc[0]["order_quarter"] == 1
    assert result.iloc[1]["order_quarter"] == 3
