"""
load.py – Loads the transformed DataFrame into PostgreSQL using SQLAlchemy.
Handles schema creation, upserts, and index creation for query performance.
"""

import logging
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.exc import SQLAlchemyError
import pandas as pd

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Schema DDL
# ---------------------------------------------------------------------------

CREATE_TABLES_SQL = """
-- Dimension: Customers
CREATE TABLE IF NOT EXISTS dim_customers (
    customer_id     VARCHAR(20) PRIMARY KEY,
    customer_name   VARCHAR(100) NOT NULL,
    customer_email  VARCHAR(150)
);

-- Dimension: Products
CREATE TABLE IF NOT EXISTS dim_products (
    product_id      VARCHAR(20) PRIMARY KEY,
    product_name    VARCHAR(150) NOT NULL,
    category        VARCHAR(80)
);

-- Dimension: Regions
CREATE TABLE IF NOT EXISTS dim_regions (
    region_id   SERIAL PRIMARY KEY,
    region_name VARCHAR(80) UNIQUE NOT NULL
);

-- Fact: Sales Orders
CREATE TABLE IF NOT EXISTS fact_sales (
    order_id            VARCHAR(20) PRIMARY KEY,
    order_date          DATE NOT NULL,
    order_year          SMALLINT,
    order_month         SMALLINT,
    order_quarter       SMALLINT,
    order_week          SMALLINT,
    order_month_name    VARCHAR(15),
    customer_id         VARCHAR(20) REFERENCES dim_customers(customer_id),
    product_id          VARCHAR(20) REFERENCES dim_products(product_id),
    region              VARCHAR(80),
    quantity            INTEGER NOT NULL,
    unit_price          NUMERIC(10, 2),
    discount            NUMERIC(5, 4),
    cost_price          NUMERIC(10, 2),
    gross_revenue       NUMERIC(12, 2),
    discount_amount     NUMERIC(12, 2),
    net_revenue         NUMERIC(12, 2),
    total_cost          NUMERIC(12, 2),
    profit              NUMERIC(12, 2),
    profit_margin_pct   NUMERIC(6, 2),
    source_file         VARCHAR(255),
    loaded_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

CREATE_INDEXES_SQL = """
CREATE INDEX IF NOT EXISTS idx_fact_sales_order_date   ON fact_sales(order_date);
CREATE INDEX IF NOT EXISTS idx_fact_sales_customer_id  ON fact_sales(customer_id);
CREATE INDEX IF NOT EXISTS idx_fact_sales_product_id   ON fact_sales(product_id);
CREATE INDEX IF NOT EXISTS idx_fact_sales_region       ON fact_sales(region);
CREATE INDEX IF NOT EXISTS idx_fact_sales_year_month   ON fact_sales(order_year, order_month);
"""


# ---------------------------------------------------------------------------
# Loader class
# ---------------------------------------------------------------------------

class RetailLoader:
    """Manages schema creation and data loading for the retail ETL pipeline."""

    def __init__(self, connection_url: str):
        """
        Args:
            connection_url: SQLAlchemy connection string, e.g.
                'postgresql+psycopg2://user:password@localhost:5432/retail_db'
        """
        self.engine = create_engine(connection_url, echo=False)
        logger.info("Database engine created.")

    # ------------------------------------------------------------------
    def create_schema(self) -> None:
        """Create all tables and indexes if they do not already exist."""
        with self.engine.begin() as conn:
            conn.execute(text(CREATE_TABLES_SQL))
            conn.execute(text(CREATE_INDEXES_SQL))
        logger.info("Schema creation/validation complete.")

    # ------------------------------------------------------------------
    def _upsert_dimension(
        self,
        conn,
        staging_table: str,
        target_table: str,
        pk_col: str,
        columns: list[str],
    ) -> int:
        """Generic upsert for dimension tables (INSERT … ON CONFLICT DO NOTHING)."""
        col_list = ", ".join(columns)
        placeholders = ", ".join([f":{c}" for c in columns])
        sql = text(
            f"""
            INSERT INTO {target_table} ({col_list})
            VALUES ({placeholders})
            ON CONFLICT ({pk_col}) DO NOTHING
            """
        )
        result = conn.execute(sql)
        return result.rowcount

    # ------------------------------------------------------------------
    def load(self, df: pd.DataFrame) -> None:
        """
        Load the transformed DataFrame into the star-schema tables.

        Strategy:
        - Dimension tables are upserted (new rows only; existing rows skipped).
        - Fact table uses the same INSERT … ON CONFLICT DO NOTHING pattern to
          avoid re-processing already-loaded orders (idempotent).

        Args:
            df: Cleaned and enriched DataFrame from transform step.
        """
        with self.engine.begin() as conn:
            # ---- dim_customers -------------------------------------------
            customers = (
                df[["customer_id", "customer_name", "customer_email"]]
                .drop_duplicates("customer_id")
            )
            for _, row in customers.iterrows():
                conn.execute(
                    text("""
                        INSERT INTO dim_customers (customer_id, customer_name, customer_email)
                        VALUES (:customer_id, :customer_name, :customer_email)
                        ON CONFLICT (customer_id) DO NOTHING
                    """),
                    row.to_dict(),
                )
            logger.info(f"Upserted {len(customers)} customer records.")

            # ---- dim_products --------------------------------------------
            products = (
                df[["product_id", "product_name", "category"]]
                .drop_duplicates("product_id")
            )
            for _, row in products.iterrows():
                conn.execute(
                    text("""
                        INSERT INTO dim_products (product_id, product_name, category)
                        VALUES (:product_id, :product_name, :category)
                        ON CONFLICT (product_id) DO NOTHING
                    """),
                    row.to_dict(),
                )
            logger.info(f"Upserted {len(products)} product records.")

            # ---- fact_sales ----------------------------------------------
            fact_cols = [
                "order_id", "order_date", "order_year", "order_month",
                "order_quarter", "order_week", "order_month_name",
                "customer_id", "product_id", "region", "quantity",
                "unit_price", "discount", "cost_price", "gross_revenue",
                "discount_amount", "net_revenue", "total_cost", "profit",
                "profit_margin_pct", "source_file",
            ]
            fact_df = df[fact_cols].copy()

            inserted = 0
            for _, row in fact_df.iterrows():
                result = conn.execute(
                    text("""
                        INSERT INTO fact_sales (
                            order_id, order_date, order_year, order_month,
                            order_quarter, order_week, order_month_name,
                            customer_id, product_id, region, quantity,
                            unit_price, discount, cost_price, gross_revenue,
                            discount_amount, net_revenue, total_cost, profit,
                            profit_margin_pct, source_file
                        ) VALUES (
                            :order_id, :order_date, :order_year, :order_month,
                            :order_quarter, :order_week, :order_month_name,
                            :customer_id, :product_id, :region, :quantity,
                            :unit_price, :discount, :cost_price, :gross_revenue,
                            :discount_amount, :net_revenue, :total_cost, :profit,
                            :profit_margin_pct, :source_file
                        ) ON CONFLICT (order_id) DO NOTHING
                    """),
                    row.to_dict(),
                )
                inserted += result.rowcount

            logger.info(f"Inserted {inserted} new rows into fact_sales.")

    # ------------------------------------------------------------------
    def close(self) -> None:
        self.engine.dispose()
        logger.info("Database connection closed.")
