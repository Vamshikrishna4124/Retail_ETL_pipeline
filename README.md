# Retail ETL Pipeline + SQL Analytics

An end-to-end data engineering project that extracts raw retail sales data from CSV files, cleans and transforms it with Python (Pandas), loads it into a structured PostgreSQL star schema using SQLAlchemy, and exposes analytical views for a Power BI KPI dashboard.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.11+ |
| Data Processing | Pandas |
| Database ORM | SQLAlchemy 2.0 |
| Database | PostgreSQL 15 |
| Analytics | SQL (CTEs, Window Functions, Views) |
| Visualisation | Power BI |
| Testing | pytest |

---

## Project Structure

```
retail-etl-pipeline/
├── data/
│   └── sales_data.csv          # Sample retail sales data (40 records)
├── etl/
│   ├── __init__.py
│   ├── extract.py              # CSV ingestion
│   ├── transform.py            # Cleaning, validation, feature engineering
│   └── load.py                 # PostgreSQL loader (star schema, upserts)
├── sql/
│   ├── analytics_queries.sql   # 10 analytical queries (CTEs, Window Functions)
│   └── views.sql               # 5 views for Power BI
├── dashboard/
│   └── POWER_BI_SETUP.md       # Step-by-step Power BI connection guide
├── tests/
│   ├── test_extract.py
│   └── test_transform.py
├── pipeline.py                 # Orchestrator (CLI entry point)
├── requirements.txt
├── .env.example
└── .gitignore
```

---

## Database Schema (Star Schema)

```
dim_customers (customer_id PK, customer_name, customer_email)
dim_products  (product_id PK, product_name, category)
                          │
                    fact_sales
                    ──────────
                    order_id PK
                    order_date, order_year, order_month, order_quarter
                    customer_id FK → dim_customers
                    product_id  FK → dim_products
                    region
                    quantity, unit_price, discount, cost_price
                    gross_revenue, discount_amount, net_revenue
                    total_cost, profit, profit_margin_pct
                    source_file, loaded_at
```

Indexes: `order_date`, `customer_id`, `product_id`, `region`, `(year, month)` — for fast reporting on large datasets.

---

## Getting Started

### 1. Clone the repository
```bash
git clone https://github.com/YOUR_USERNAME/retail-etl-pipeline.git
cd retail-etl-pipeline
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure the database
```bash
cp .env.example .env
# Edit .env and set your DATABASE_URL
```
Example:
```
DATABASE_URL=postgresql+psycopg2://postgres:password@localhost:5432/retail_db
```

### 4. Create the PostgreSQL database
```sql
CREATE DATABASE retail_db;
```

### 5. Run the pipeline
```bash
python pipeline.py
```

Optional flags:
```bash
python pipeline.py --data-dir data/ --log-level DEBUG
```

### 6. Run tests
```bash
pytest tests/ -v
```

---

## ETL Pipeline Details

### Extract (`etl/extract.py`)
- Reads all `.csv` files from the configured data directory.
- Tags each row with its `source_file` for lineage tracking.
- Validates the file exists and is non-empty before returning.

### Transform (`etl/transform.py`)
- **Schema validation** – asserts all required columns are present.
- **Deduplication** – removes duplicate `order_id` rows.
- **Null handling** – drops rows missing critical keys; fills optional nulls with safe defaults.
- **Type casting** – parses dates, coerces numerics, enforces int quantity.
- **Business validation** – rejects rows with zero/negative quantity or price, or discounts outside [0, 1].
- **Feature engineering** – derives `gross_revenue`, `net_revenue`, `profit`, `profit_margin_pct`, year/month/quarter/week parts, normalises text casing.

### Load (`etl/load.py`)
- Creates the star schema (tables + indexes) if they don't exist.
- **Idempotent upserts** using `INSERT … ON CONFLICT DO NOTHING` — safe to re-run without duplicating data.
- Loads dimension tables first, then the fact table.

---

## SQL Analytics

Ten production-grade queries in `sql/analytics_queries.sql`:

| # | Query | Techniques Used |
|---|-------|----------------|
| 1 | Monthly Revenue & Profit Trend | Aggregation, GROUP BY |
| 2 | Top 10 Customers by Revenue | JOIN, ORDER BY, LIMIT |
| 3 | Regional Revenue Breakdown | GROUP BY ROLLUP |
| 4 | Product Category Performance | JOIN, HAVING |
| 5 | Top Products per Category | CTE, RANK() OVER PARTITION BY |
| 6 | Customer Retention (New vs Returning) | CTE, ROW_NUMBER(), CASE |
| 7 | Cumulative Revenue by Month | SUM() OVER ORDER BY |
| 8 | Month-over-Month Growth % | LAG(), NULLIF |
| 9 | Customer Lifetime Value + Tiers | CTE, NTILE() |
| 10 | Discount Impact Analysis | CASE WHEN bucketing, CTE |

Five views in `sql/views.sql` optimised for Power BI import:
`vw_monthly_sales`, `vw_product_performance`, `vw_regional_summary`, `vw_customer_summary`, `vw_kpi_summary`

---

## Power BI Dashboard

See [`dashboard/POWER_BI_SETUP.md`](dashboard/POWER_BI_SETUP.md) for the full connection guide.

**Dashboard pages:**
1. **Executive Summary** – KPI cards (Revenue, Profit, AOV, Margin, Orders, Customers)
2. **Sales Trends** – Monthly line chart, cumulative revenue, MoM growth
3. **Product Analysis** – Top products bar chart, category donut, product table
4. **Regional Performance** – Revenue and profit by region
5. **Customer Insights** – Top customers, New vs Returning donut, CLV scatter

---

## Key Results (Sample Data)

| KPI | Value |
|-----|-------|
| Total Orders | 40 |
| Total Customers | 15 |
| Gross Revenue | ~$10,200 |
| Net Revenue | ~$9,400 |
| Total Profit | ~$5,100 |
| Avg Profit Margin | ~54% |

---

## License

MIT License – free to use, modify, and distribute.
