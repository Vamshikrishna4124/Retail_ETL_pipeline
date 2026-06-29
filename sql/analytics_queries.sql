-- =============================================================
-- Retail ETL Pipeline – SQL Analytics Queries
-- Database: PostgreSQL
-- =============================================================


-- =============================================================
-- 1. MONTHLY REVENUE & PROFIT TREND
--    Uses: Aggregation, DATE_TRUNC, ORDER BY
-- =============================================================
SELECT
    order_year,
    order_month,
    order_month_name,
    COUNT(DISTINCT order_id)            AS total_orders,
    SUM(quantity)                       AS total_units_sold,
    ROUND(SUM(gross_revenue)::NUMERIC, 2)   AS gross_revenue,
    ROUND(SUM(discount_amount)::NUMERIC, 2) AS total_discounts,
    ROUND(SUM(net_revenue)::NUMERIC, 2)     AS net_revenue,
    ROUND(SUM(profit)::NUMERIC, 2)          AS total_profit,
    ROUND(AVG(profit_margin_pct)::NUMERIC, 2) AS avg_profit_margin
FROM fact_sales
GROUP BY order_year, order_month, order_month_name
ORDER BY order_year, order_month;


-- =============================================================
-- 2. TOP 10 CUSTOMERS BY NET REVENUE
--    Uses: JOIN, GROUP BY, ORDER BY, LIMIT
-- =============================================================
SELECT
    c.customer_id,
    c.customer_name,
    COUNT(DISTINCT fs.order_id)             AS total_orders,
    SUM(fs.quantity)                        AS total_units,
    ROUND(SUM(fs.net_revenue)::NUMERIC, 2)  AS total_net_revenue,
    ROUND(SUM(fs.profit)::NUMERIC, 2)       AS total_profit,
    ROUND(AVG(fs.profit_margin_pct)::NUMERIC, 2) AS avg_margin
FROM fact_sales fs
JOIN dim_customers c ON fs.customer_id = c.customer_id
GROUP BY c.customer_id, c.customer_name
ORDER BY total_net_revenue DESC
LIMIT 10;


-- =============================================================
-- 3. REGIONAL REVENUE BREAKDOWN
--    Uses: GROUP BY, ROLLUP for subtotals
-- =============================================================
SELECT
    COALESCE(region, 'ALL REGIONS')             AS region,
    COUNT(DISTINCT order_id)                    AS orders,
    ROUND(SUM(net_revenue)::NUMERIC, 2)         AS net_revenue,
    ROUND(SUM(profit)::NUMERIC, 2)              AS profit,
    ROUND(
        SUM(profit) / NULLIF(SUM(net_revenue), 0) * 100
        , 2
    )                                           AS profit_margin_pct
FROM fact_sales
GROUP BY ROLLUP(region)
ORDER BY net_revenue DESC NULLS LAST;


-- =============================================================
-- 4. PRODUCT CATEGORY PERFORMANCE
--    Uses: JOIN, GROUP BY, HAVING
-- =============================================================
SELECT
    p.category,
    COUNT(DISTINCT fs.order_id)             AS total_orders,
    SUM(fs.quantity)                        AS units_sold,
    ROUND(SUM(fs.gross_revenue)::NUMERIC, 2)  AS gross_revenue,
    ROUND(SUM(fs.net_revenue)::NUMERIC, 2)    AS net_revenue,
    ROUND(SUM(fs.profit)::NUMERIC, 2)         AS profit,
    ROUND(AVG(fs.profit_margin_pct)::NUMERIC, 2) AS avg_margin_pct
FROM fact_sales fs
JOIN dim_products p ON fs.product_id = p.product_id
GROUP BY p.category
HAVING SUM(fs.net_revenue) > 0
ORDER BY net_revenue DESC;


-- =============================================================
-- 5. TOP PRODUCTS BY REVENUE PER CATEGORY (Window Function)
--    Uses: CTE, RANK() OVER (PARTITION BY)
-- =============================================================
WITH product_revenue AS (
    SELECT
        p.category,
        p.product_name,
        ROUND(SUM(fs.net_revenue)::NUMERIC, 2) AS net_revenue,
        ROUND(SUM(fs.profit)::NUMERIC, 2)      AS profit,
        SUM(fs.quantity)                        AS units_sold
    FROM fact_sales fs
    JOIN dim_products p ON fs.product_id = p.product_id
    GROUP BY p.category, p.product_name
),
ranked AS (
    SELECT
        *,
        RANK() OVER (PARTITION BY category ORDER BY net_revenue DESC) AS rank_in_category
    FROM product_revenue
)
SELECT *
FROM ranked
WHERE rank_in_category <= 3
ORDER BY category, rank_in_category;


-- =============================================================
-- 6. CUSTOMER RETENTION – RETURNING VS NEW (Window Function + CTE)
--    Uses: CTE, ROW_NUMBER(), CASE
-- =============================================================
WITH customer_orders AS (
    SELECT
        customer_id,
        order_id,
        order_date,
        ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date) AS purchase_number
    FROM fact_sales
),
order_type AS (
    SELECT
        co.order_id,
        co.customer_id,
        co.order_date,
        CASE WHEN co.purchase_number = 1 THEN 'New' ELSE 'Returning' END AS customer_type
    FROM customer_orders co
)
SELECT
    ot.customer_type,
    COUNT(DISTINCT ot.customer_id)              AS customers,
    COUNT(DISTINCT ot.order_id)                 AS orders,
    ROUND(SUM(fs.net_revenue)::NUMERIC, 2)      AS total_revenue
FROM order_type ot
JOIN fact_sales fs ON ot.order_id = fs.order_id
GROUP BY ot.customer_type
ORDER BY total_revenue DESC;


-- =============================================================
-- 7. RUNNING CUMULATIVE REVENUE BY MONTH (Window Function)
--    Uses: SUM() OVER (ORDER BY …), CTE
-- =============================================================
WITH monthly AS (
    SELECT
        order_year,
        order_month,
        order_month_name,
        ROUND(SUM(net_revenue)::NUMERIC, 2) AS monthly_revenue
    FROM fact_sales
    GROUP BY order_year, order_month, order_month_name
)
SELECT
    order_year,
    order_month_name,
    monthly_revenue,
    ROUND(
        SUM(monthly_revenue) OVER (ORDER BY order_year, order_month)
        ::NUMERIC, 2
    ) AS cumulative_revenue
FROM monthly
ORDER BY order_year, order_month;


-- =============================================================
-- 8. MONTH-OVER-MONTH REVENUE GROWTH % (Window Function)
--    Uses: LAG(), NULLIF, arithmetic
-- =============================================================
WITH monthly_rev AS (
    SELECT
        order_year,
        order_month,
        order_month_name,
        ROUND(SUM(net_revenue)::NUMERIC, 2) AS net_revenue
    FROM fact_sales
    GROUP BY order_year, order_month, order_month_name
)
SELECT
    order_year,
    order_month_name,
    net_revenue,
    LAG(net_revenue) OVER (ORDER BY order_year, order_month) AS prev_month_revenue,
    ROUND(
        (net_revenue - LAG(net_revenue) OVER (ORDER BY order_year, order_month))
        / NULLIF(LAG(net_revenue) OVER (ORDER BY order_year, order_month), 0) * 100
        , 2
    ) AS mom_growth_pct
FROM monthly_rev
ORDER BY order_year, order_month;


-- =============================================================
-- 9. CUSTOMER LIFETIME VALUE (CLV) WITH QUINTILE RANKING
--    Uses: CTE, NTILE() window function
-- =============================================================
WITH clv AS (
    SELECT
        c.customer_id,
        c.customer_name,
        COUNT(DISTINCT fs.order_id)             AS total_orders,
        ROUND(SUM(fs.net_revenue)::NUMERIC, 2)  AS lifetime_revenue,
        ROUND(SUM(fs.profit)::NUMERIC, 2)       AS lifetime_profit,
        MIN(fs.order_date)                      AS first_order_date,
        MAX(fs.order_date)                      AS last_order_date
    FROM fact_sales fs
    JOIN dim_customers c ON fs.customer_id = c.customer_id
    GROUP BY c.customer_id, c.customer_name
)
SELECT
    *,
    NTILE(5) OVER (ORDER BY lifetime_revenue DESC) AS revenue_quintile,
    CASE NTILE(5) OVER (ORDER BY lifetime_revenue DESC)
        WHEN 1 THEN 'Platinum'
        WHEN 2 THEN 'Gold'
        WHEN 3 THEN 'Silver'
        WHEN 4 THEN 'Bronze'
        ELSE 'Standard'
    END AS customer_tier
FROM clv
ORDER BY lifetime_revenue DESC;


-- =============================================================
-- 10. DISCOUNT IMPACT ANALYSIS
--     Uses: CASE WHEN bucketing, GROUP BY, CTEs
-- =============================================================
WITH bucketed AS (
    SELECT
        order_id,
        net_revenue,
        profit,
        CASE
            WHEN discount = 0             THEN 'No Discount'
            WHEN discount <= 0.05         THEN '1–5%'
            WHEN discount <= 0.10         THEN '6–10%'
            ELSE '> 10%'
        END AS discount_bucket
    FROM fact_sales
)
SELECT
    discount_bucket,
    COUNT(*)                                    AS orders,
    ROUND(AVG(net_revenue)::NUMERIC, 2)         AS avg_order_value,
    ROUND(AVG(profit)::NUMERIC, 2)              AS avg_profit,
    ROUND(SUM(net_revenue)::NUMERIC, 2)         AS total_revenue
FROM bucketed
GROUP BY discount_bucket
ORDER BY total_revenue DESC;
