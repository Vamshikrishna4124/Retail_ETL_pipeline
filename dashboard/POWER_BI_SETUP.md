# Power BI Dashboard – Setup Guide

## Prerequisites
- Power BI Desktop (free download: https://powerbi.microsoft.com)
- PostgreSQL ODBC driver or use DirectQuery via the built-in PostgreSQL connector

---

## Connecting Power BI to PostgreSQL

1. Open **Power BI Desktop → Get Data → Database → PostgreSQL database**
2. Enter:
   - **Server:** `localhost` (or your host)
   - **Database:** `retail_db`
3. Select **Import** mode (or DirectQuery for live data)
4. Load these views (created by `sql/views.sql`):
   - `vw_monthly_sales`
   - `vw_product_performance`
   - `vw_regional_summary`
   - `vw_customer_summary`
   - `vw_kpi_summary`

---

## Recommended Dashboard Pages

### Page 1 – Executive Summary (KPI Cards)
| Visual | Source | Field |
|--------|--------|-------|
| Card – Total Revenue | `vw_kpi_summary` | `total_net_revenue` |
| Card – Total Profit | `vw_kpi_summary` | `total_profit` |
| Card – Avg Order Value | `vw_kpi_summary` | `avg_order_value` |
| Card – Avg Margin % | `vw_kpi_summary` | `avg_profit_margin` |
| Card – Total Orders | `vw_kpi_summary` | `total_orders` |
| Card – Total Customers | `vw_kpi_summary` | `total_customers` |

### Page 2 – Sales Trends
| Visual | Source | X-axis | Y-axis |
|--------|--------|--------|--------|
| Line Chart – Monthly Revenue | `vw_monthly_sales` | `month_name` | `net_revenue` |
| Combo Chart – Revenue vs Profit | `vw_monthly_sales` | `month_name` | `net_revenue`, `profit` |
| Line Chart – Cumulative Revenue | `vw_monthly_sales` | `month_name` | `cumulative_revenue` |

### Page 3 – Product Analysis
| Visual | Source | Field |
|--------|--------|-------|
| Bar Chart – Top Products by Revenue | `vw_product_performance` | `product_name`, `net_revenue` |
| Donut Chart – Revenue by Category | `vw_product_performance` | `category`, `net_revenue` |
| Table – Full Product KPIs | `vw_product_performance` | all columns |

### Page 4 – Regional Performance
| Visual | Source | Field |
|--------|--------|-------|
| Filled Map / Bar Chart | `vw_regional_summary` | `region`, `net_revenue` |
| Clustered Bar – Profit by Region | `vw_regional_summary` | `region`, `profit` |

### Page 5 – Customer Insights
| Visual | Source | Field |
|--------|--------|-------|
| Bar Chart – Top 10 Customers | `vw_customer_summary` | `customer_name`, `lifetime_revenue` |
| Donut – New vs Returning | `vw_customer_summary` | `customer_type`, count |
| Scatter – Orders vs Revenue | `vw_customer_summary` | `total_orders`, `lifetime_revenue` |

---

## DAX Measures (Optional)

```dax
-- Profit Margin %
Profit Margin % = DIVIDE(SUM(vw_kpi_summary[total_profit]), SUM(vw_kpi_summary[total_net_revenue])) * 100

-- MoM Revenue Growth
MoM Growth % =
VAR currentMonth = SUM(vw_monthly_sales[net_revenue])
VAR prevMonth = CALCULATE(SUM(vw_monthly_sales[net_revenue]), DATEADD(vw_monthly_sales[month], -1, MONTH))
RETURN DIVIDE(currentMonth - prevMonth, prevMonth) * 100
```
