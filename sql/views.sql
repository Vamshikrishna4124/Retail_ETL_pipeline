-- =============================================================
-- views.sql – Materialized Views for Power BI Dashboard
-- Run this after the ETL pipeline has loaded data.
-- =============================================================

-- Drop existing views for clean re-creation
DROP VIEW IF EXISTS vw_monthly_sales CASCADE;
DROP VIEW IF EXISTS vw_product_performance CASCADE;
DROP VIEW IF EXISTS vw_regional_summary CASCADE;
DROP VIEW IF EXISTS vw_customer_summary CASCADE;
DROP VIEW IF EXISTS vw_kpi_summary CASCADE;


-- =============================================================
-- Monthly Sales View (used by: Line Chart, KPI Cards)
-- =============================================================
CREATE VIEW vw_monthly_sales AS
SELECT
    order_year                                      AS year,
    order_month                                     AS month,
    order_month_name                                AS month_name,
    order_quarter                                   AS quarter,
    COUNT(DISTINCT order_id)                        AS total_orders,
    SUM(quantity)                                   AS units_sold,
    ROUND(SUM(gross_revenue)::NUMERIC, 2)           AS gross_revenue,
    ROUND(SUM(net_revenue)::NUMERIC, 2)             AS net_revenue,
    ROUND(SUM(profit)::NUMERIC, 2)                  AS profit,
    ROUND(AVG(profit_margin_pct)::NUMERIC, 2)       AS avg_margin_pct,
    ROUND(
        SUM(net_revenue) OVER (ORDER BY order_year, order_month)
        ::NUMERIC, 2
    )                                               AS cumulative_revenue
FROM fact_sales
GROUP BY order_year, order_month, order_month_name, order_quarter;


-- =============================================================
-- Product Performance View (used by: Bar Chart, Table)
-- =============================================================
CREATE VIEW vw_product_performance AS
SELECT
    p.product_id,
    p.product_name,
    p.category,
    SUM(fs.quantity)                                AS units_sold,
    COUNT(DISTINCT fs.order_id)                     AS total_orders,
    ROUND(SUM(fs.net_revenue)::NUMERIC, 2)          AS net_revenue,
    ROUND(SUM(fs.profit)::NUMERIC, 2)               AS profit,
    ROUND(AVG(fs.profit_margin_pct)::NUMERIC, 2)    AS avg_margin_pct,
    RANK() OVER (ORDER BY SUM(fs.net_revenue) DESC) AS revenue_rank
FROM fact_sales fs
JOIN dim_products p ON fs.product_id = p.product_id
GROUP BY p.product_id, p.product_name, p.category;


-- =============================================================
-- Regional Summary View (used by: Map / Donut Chart)
-- =============================================================
CREATE VIEW vw_regional_summary AS
SELECT
    region,
    COUNT(DISTINCT customer_id)                     AS unique_customers,
    COUNT(DISTINCT order_id)                        AS total_orders,
    SUM(quantity)                                   AS units_sold,
    ROUND(SUM(net_revenue)::NUMERIC, 2)             AS net_revenue,
    ROUND(SUM(profit)::NUMERIC, 2)                  AS profit,
    ROUND(
        SUM(profit) / NULLIF(SUM(net_revenue), 0) * 100
        ::NUMERIC, 2
    )                                               AS profit_margin_pct
FROM fact_sales
GROUP BY region;


-- =============================================================
-- Customer Summary View (used by: Customer Retention Tile)
-- =============================================================
CREATE VIEW vw_customer_summary AS
WITH ranked AS (
    SELECT
        customer_id,
        order_id,
        order_date,
        net_revenue,
        profit,
        ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date) AS rn
    FROM fact_sales
)
SELECT
    c.customer_id,
    c.customer_name,
    COUNT(DISTINCT r.order_id)                      AS total_orders,
    ROUND(SUM(r.net_revenue)::NUMERIC, 2)           AS lifetime_revenue,
    ROUND(SUM(r.profit)::NUMERIC, 2)                AS lifetime_profit,
    MIN(r.order_date)                               AS first_order,
    MAX(r.order_date)                               AS last_order,
    CASE WHEN COUNT(DISTINCT r.order_id) > 1
         THEN 'Returning' ELSE 'New' END            AS customer_type
FROM ranked r
JOIN dim_customers c ON r.customer_id = c.customer_id
GROUP BY c.customer_id, c.customer_name;


-- =============================================================
-- KPI Summary View (single-row tile for Power BI)
-- =============================================================
CREATE VIEW vw_kpi_summary AS
SELECT
    COUNT(DISTINCT order_id)                        AS total_orders,
    COUNT(DISTINCT customer_id)                     AS total_customers,
    COUNT(DISTINCT product_id)                      AS total_products,
    ROUND(SUM(gross_revenue)::NUMERIC, 2)           AS total_gross_revenue,
    ROUND(SUM(net_revenue)::NUMERIC, 2)             AS total_net_revenue,
    ROUND(SUM(profit)::NUMERIC, 2)                  AS total_profit,
    ROUND(AVG(profit_margin_pct)::NUMERIC, 2)       AS avg_profit_margin,
    ROUND(AVG(net_revenue)::NUMERIC, 2)             AS avg_order_value
FROM fact_sales;
