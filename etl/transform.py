"""
transform.py – Cleans, validates, and enriches raw retail sales data.
"""

import pandas as pd
import logging

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Validation helpers
# ---------------------------------------------------------------------------

REQUIRED_COLUMNS = [
    "order_id", "order_date", "customer_id", "customer_name",
    "customer_email", "region", "product_id", "product_name",
    "category", "quantity", "unit_price", "discount", "cost_price",
]


def _validate_schema(df: pd.DataFrame) -> None:
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")


def _drop_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)
    df = df.drop_duplicates(subset=["order_id"])
    dropped = before - len(df)
    if dropped:
        logger.warning(f"Dropped {dropped} duplicate order_id rows.")
    return df


def _handle_nulls(df: pd.DataFrame) -> pd.DataFrame:
    # Drop rows where critical identifiers are null
    critical = ["order_id", "customer_id", "product_id", "order_date"]
    before = len(df)
    df = df.dropna(subset=critical)
    dropped = before - len(df)
    if dropped:
        logger.warning(f"Dropped {dropped} rows with null critical fields.")

    # Fill optional nulls with safe defaults
    df["discount"] = df["discount"].fillna(0.0)
    df["region"] = df["region"].fillna("Unknown")
    return df


def _cast_types(df: pd.DataFrame) -> pd.DataFrame:
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(0).astype(int)
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce").fillna(0.0)
    df["discount"] = pd.to_numeric(df["discount"], errors="coerce").fillna(0.0)
    df["cost_price"] = pd.to_numeric(df["cost_price"], errors="coerce").fillna(0.0)
    return df


def _validate_values(df: pd.DataFrame) -> pd.DataFrame:
    before = len(df)

    # Remove rows with non-positive quantity or price
    df = df[df["quantity"] > 0]
    df = df[df["unit_price"] > 0]

    # Discount must be between 0 and 1 (percentage as decimal)
    df = df[(df["discount"] >= 0) & (df["discount"] <= 1)]

    dropped = before - len(df)
    if dropped:
        logger.warning(f"Dropped {dropped} rows failing business validation.")
    return df


# ---------------------------------------------------------------------------
# Feature engineering
# ---------------------------------------------------------------------------

def _add_derived_columns(df: pd.DataFrame) -> pd.DataFrame:
    df["gross_revenue"] = df["quantity"] * df["unit_price"]
    df["discount_amount"] = df["gross_revenue"] * df["discount"]
    df["net_revenue"] = df["gross_revenue"] - df["discount_amount"]
    df["total_cost"] = df["quantity"] * df["cost_price"]
    df["profit"] = df["net_revenue"] - df["total_cost"]
    df["profit_margin_pct"] = (df["profit"] / df["net_revenue"].replace(0, pd.NA) * 100).round(2)

    df["order_year"] = df["order_date"].dt.year
    df["order_month"] = df["order_date"].dt.month
    df["order_quarter"] = df["order_date"].dt.quarter
    df["order_month_name"] = df["order_date"].dt.strftime("%B")
    df["order_week"] = df["order_date"].dt.isocalendar().week.astype(int)

    df["customer_name"] = df["customer_name"].str.strip().str.title()
    df["region"] = df["region"].str.strip().str.title()
    df["category"] = df["category"].str.strip().str.title()
    df["product_name"] = df["product_name"].str.strip().str.title()

    return df


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def transform(df: pd.DataFrame) -> pd.DataFrame:
    """
    Full transformation pipeline: validate → clean → cast → enrich.

    Args:
        df: Raw DataFrame from the extract step.

    Returns:
        Cleaned and enriched DataFrame ready for loading.
    """
    _validate_schema(df)
    df = _drop_duplicates(df)
    df = _handle_nulls(df)
    df = _cast_types(df)
    df = _validate_values(df)
    df = _add_derived_columns(df)

    logger.info(f"Transformation complete. Output shape: {df.shape}")
    return df
