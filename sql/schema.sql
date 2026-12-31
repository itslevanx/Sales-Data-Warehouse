-- Modelo estrella: una fila de fact_sales = una línea de pedido.
-- Sintaxis compartida entre PostgreSQL y SQLite.
CREATE TABLE IF NOT EXISTS dim_date (
    date_key INTEGER PRIMARY KEY,
    sale_date DATE NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_label VARCHAR(7) NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_product (
    product_id VARCHAR(32) PRIMARY KEY,
    product_name VARCHAR(120) NOT NULL,
    category VARCHAR(80) NOT NULL,
    list_price_cents INTEGER NOT NULL CHECK (list_price_cents > 0),
    unit_cost_cents INTEGER NOT NULL CHECK (unit_cost_cents >= 0)
);

CREATE TABLE IF NOT EXISTS dim_store (
    store_id VARCHAR(32) PRIMARY KEY,
    store_name VARCHAR(120) NOT NULL,
    region VARCHAR(50) NOT NULL,
    channel VARCHAR(50) NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_sales (
    line_id VARCHAR(40) PRIMARY KEY,
    order_id VARCHAR(32) NOT NULL,
    date_key INTEGER NOT NULL REFERENCES dim_date(date_key),
    product_id VARCHAR(32) NOT NULL REFERENCES dim_product(product_id),
    store_id VARCHAR(32) NOT NULL REFERENCES dim_store(store_id),
    quantity INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 1000),
    unit_price_cents INTEGER NOT NULL CHECK (unit_price_cents > 0),
    discount_pct INTEGER NOT NULL CHECK (discount_pct BETWEEN 0 AND 100),
    unit_cost_cents INTEGER NOT NULL CHECK (unit_cost_cents >= 0),
    gross_cents BIGINT NOT NULL,
    discount_cents BIGINT NOT NULL,
    net_cents BIGINT NOT NULL,
    cost_cents BIGINT NOT NULL,
    margin_cents BIGINT NOT NULL,
    CHECK (gross_cents = quantity * CAST(unit_price_cents AS BIGINT)),
    CHECK (net_cents = gross_cents - discount_cents),
    CHECK (cost_cents = quantity * CAST(unit_cost_cents AS BIGINT)),
    CHECK (margin_cents = net_cents - cost_cents)
);

CREATE INDEX IF NOT EXISTS fact_sales_date_idx ON fact_sales(date_key);
CREATE INDEX IF NOT EXISTS fact_sales_product_idx ON fact_sales(product_id);
CREATE INDEX IF NOT EXISTS fact_sales_store_idx ON fact_sales(store_id);
CREATE INDEX IF NOT EXISTS fact_sales_order_idx ON fact_sales(order_id);

CREATE VIEW IF NOT EXISTS sales_flat AS
SELECT f.line_id, f.order_id, d.sale_date, d.year, d.quarter, d.month, d.month_label,
       p.product_id, p.product_name, p.category, s.store_id, s.store_name, s.region, s.channel,
       f.quantity, f.discount_pct, f.gross_cents, f.discount_cents, f.net_cents,
       f.cost_cents, f.margin_cents
FROM fact_sales f
JOIN dim_date d ON f.date_key = d.date_key
JOIN dim_product p ON p.product_id = f.product_id
JOIN dim_store s ON s.store_id = f.store_id;
