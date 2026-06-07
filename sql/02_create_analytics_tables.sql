-- ============================================================
-- RetailOps BI
-- 02_create_analytics_tables.sql
--
-- Objetivo:
-- Crear y poblar tablas analíticas tipo dimensión/hecho a partir
-- de staging. Este script se ejecuta después de cargar staging.
--
-- Nota de diseño:
-- Los pagos se agregan a nivel order_id antes de integrarlos,
-- evitando duplicar ingresos al unir items y payments.
-- ============================================================

DROP VIEW IF EXISTS vw_ml_training_dataset CASCADE;
DROP VIEW IF EXISTS vw_ml_model_metrics_latest CASCADE;
DROP VIEW IF EXISTS vw_ml_high_risk_orders CASCADE;
DROP VIEW IF EXISTS vw_ml_risk_by_category CASCADE;
DROP VIEW IF EXISTS vw_ml_risk_by_state CASCADE;
DROP VIEW IF EXISTS vw_ml_risk_summary CASCADE;
DROP VIEW IF EXISTS vw_outliers_price_freight CASCADE;
DROP VIEW IF EXISTS vw_data_quality_summary CASCADE;
DROP VIEW IF EXISTS vw_payment_mix CASCADE;
DROP VIEW IF EXISTS vw_delivery_performance CASCADE;
DROP VIEW IF EXISTS vw_freight_by_state CASCADE;
DROP VIEW IF EXISTS vw_sales_by_category CASCADE;
DROP VIEW IF EXISTS vw_sales_by_city CASCADE;
DROP VIEW IF EXISTS vw_sales_by_state CASCADE;
DROP VIEW IF EXISTS vw_sales_by_month CASCADE;
DROP VIEW IF EXISTS vw_sales_summary CASCADE;

DROP TABLE IF EXISTS ml_delivery_risk_scores CASCADE;
DROP TABLE IF EXISTS ml_model_metrics CASCADE;
DROP TABLE IF EXISTS ml_delivery_training_dataset CASCADE;
DROP TABLE IF EXISTS fact_order_payments CASCADE;
DROP TABLE IF EXISTS fact_order_items CASCADE;
DROP TABLE IF EXISTS fact_orders CASCADE;
DROP TABLE IF EXISTS dim_sellers CASCADE;
DROP TABLE IF EXISTS dim_products CASCADE;
DROP TABLE IF EXISTS dim_customers CASCADE;

CREATE TABLE dim_customers (
    customer_id VARCHAR(40) PRIMARY KEY,
    customer_unique_id VARCHAR(40),
    customer_zip_code_prefix INTEGER,
    customer_city TEXT,
    customer_state VARCHAR(5)
);

CREATE TABLE dim_products (
    product_id VARCHAR(40) PRIMARY KEY,
    product_category_name TEXT,
    product_category_name_english TEXT,
    product_category_standard TEXT NOT NULL,
    product_name_length INTEGER,
    product_description_length INTEGER,
    product_photos_qty INTEGER,
    product_weight_g NUMERIC(14, 2),
    product_length_cm NUMERIC(14, 2),
    product_height_cm NUMERIC(14, 2),
    product_width_cm NUMERIC(14, 2),
    product_volume_cm3 NUMERIC(18, 2)
);

CREATE TABLE dim_sellers (
    seller_id VARCHAR(40) PRIMARY KEY,
    seller_zip_code_prefix INTEGER,
    seller_city TEXT,
    seller_state VARCHAR(5)
);

CREATE TABLE fact_orders (
    order_id VARCHAR(40) PRIMARY KEY,
    customer_id VARCHAR(40) NOT NULL REFERENCES dim_customers(customer_id),
    order_status VARCHAR(30),
    order_purchase_timestamp TIMESTAMP,
    order_approved_at TIMESTAMP,
    order_delivered_carrier_date TIMESTAMP,
    order_delivered_customer_date TIMESTAMP,
    order_estimated_delivery_date TIMESTAMP,
    purchase_date DATE,
    purchase_month DATE,
    purchase_hour INTEGER,
    purchase_dayofweek INTEGER,
    purchase_quarter INTEGER,
    is_delivered BOOLEAN,
    is_late_delivery BOOLEAN,
    actual_delivery_days NUMERIC(14, 4),
    estimated_delivery_days NUMERIC(14, 4),
    approval_days NUMERIC(14, 4),
    delay_days NUMERIC(14, 4)
);

CREATE TABLE fact_order_items (
    order_id VARCHAR(40) NOT NULL REFERENCES fact_orders(order_id),
    order_item_id INTEGER NOT NULL,
    product_id VARCHAR(40) REFERENCES dim_products(product_id),
    seller_id VARCHAR(40) REFERENCES dim_sellers(seller_id),
    shipping_limit_date TIMESTAMP,
    price NUMERIC(14, 2),
    freight_value NUMERIC(14, 2),
    freight_ratio NUMERIC(18, 6),
    shipping_limit_days NUMERIC(14, 4),
    PRIMARY KEY (order_id, order_item_id)
);

CREATE TABLE fact_order_payments (
    order_id VARCHAR(40) PRIMARY KEY REFERENCES fact_orders(order_id),
    payment_total NUMERIC(14, 2),
    payment_rows INTEGER,
    max_installments INTEGER,
    payment_methods_count INTEGER,
    main_payment_type VARCHAR(40)
);

INSERT INTO dim_customers (
    customer_id,
    customer_unique_id,
    customer_zip_code_prefix,
    customer_city,
    customer_state
)
SELECT
    customer_id,
    customer_unique_id,
    customer_zip_code_prefix,
    customer_city,
    customer_state
FROM stg_customers;

INSERT INTO dim_products (
    product_id,
    product_category_name,
    product_category_name_english,
    product_category_standard,
    product_name_length,
    product_description_length,
    product_photos_qty,
    product_weight_g,
    product_length_cm,
    product_height_cm,
    product_width_cm,
    product_volume_cm3
)
SELECT
    p.product_id,
    p.product_category_name,
    t.product_category_name_english,
    COALESCE(NULLIF(t.product_category_name_english, ''), NULLIF(p.product_category_name, ''), 'unknown') AS product_category_standard,
    p.product_name_lenght,
    p.product_description_lenght,
    p.product_photos_qty,
    p.product_weight_g,
    p.product_length_cm,
    p.product_height_cm,
    p.product_width_cm,
    CASE
        WHEN p.product_length_cm IS NULL OR p.product_height_cm IS NULL OR p.product_width_cm IS NULL THEN NULL
        ELSE p.product_length_cm * p.product_height_cm * p.product_width_cm
    END AS product_volume_cm3
FROM stg_products p
LEFT JOIN stg_category_translation t
    ON p.product_category_name = t.product_category_name;

INSERT INTO dim_sellers (
    seller_id,
    seller_zip_code_prefix,
    seller_city,
    seller_state
)
SELECT
    seller_id,
    seller_zip_code_prefix,
    seller_city,
    seller_state
FROM stg_sellers;

INSERT INTO fact_orders (
    order_id,
    customer_id,
    order_status,
    order_purchase_timestamp,
    order_approved_at,
    order_delivered_carrier_date,
    order_delivered_customer_date,
    order_estimated_delivery_date,
    purchase_date,
    purchase_month,
    purchase_hour,
    purchase_dayofweek,
    purchase_quarter,
    is_delivered,
    is_late_delivery,
    actual_delivery_days,
    estimated_delivery_days,
    approval_days,
    delay_days
)
SELECT
    o.order_id,
    o.customer_id,
    o.order_status,
    o.order_purchase_timestamp,
    o.order_approved_at,
    o.order_delivered_carrier_date,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    o.order_purchase_timestamp::DATE AS purchase_date,
    DATE_TRUNC('month', o.order_purchase_timestamp)::DATE AS purchase_month,
    EXTRACT(HOUR FROM o.order_purchase_timestamp)::INTEGER AS purchase_hour,
    EXTRACT(DOW FROM o.order_purchase_timestamp)::INTEGER AS purchase_dayofweek,
    EXTRACT(QUARTER FROM o.order_purchase_timestamp)::INTEGER AS purchase_quarter,
    (o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL) AS is_delivered,
    CASE
        WHEN o.order_status = 'delivered'
             AND o.order_delivered_customer_date IS NOT NULL
             AND o.order_estimated_delivery_date IS NOT NULL
        THEN o.order_delivered_customer_date > o.order_estimated_delivery_date
        ELSE NULL
    END AS is_late_delivery,
    CASE
        WHEN o.order_delivered_customer_date IS NOT NULL
        THEN EXTRACT(EPOCH FROM (o.order_delivered_customer_date - o.order_purchase_timestamp)) / 86400.0
        ELSE NULL
    END AS actual_delivery_days,
    CASE
        WHEN o.order_estimated_delivery_date IS NOT NULL
        THEN EXTRACT(EPOCH FROM (o.order_estimated_delivery_date - o.order_purchase_timestamp)) / 86400.0
        ELSE NULL
    END AS estimated_delivery_days,
    CASE
        WHEN o.order_approved_at IS NOT NULL
        THEN EXTRACT(EPOCH FROM (o.order_approved_at - o.order_purchase_timestamp)) / 86400.0
        ELSE NULL
    END AS approval_days,
    CASE
        WHEN o.order_delivered_customer_date IS NOT NULL AND o.order_estimated_delivery_date IS NOT NULL
        THEN EXTRACT(EPOCH FROM (o.order_delivered_customer_date - o.order_estimated_delivery_date)) / 86400.0
        ELSE NULL
    END AS delay_days
FROM stg_orders o;

INSERT INTO fact_order_items (
    order_id,
    order_item_id,
    product_id,
    seller_id,
    shipping_limit_date,
    price,
    freight_value,
    freight_ratio,
    shipping_limit_days
)
SELECT
    i.order_id,
    i.order_item_id,
    i.product_id,
    i.seller_id,
    i.shipping_limit_date,
    i.price,
    i.freight_value,
    CASE
        WHEN i.price IS NOT NULL AND i.price > 0 THEN i.freight_value / i.price
        ELSE NULL
    END AS freight_ratio,
    CASE
        WHEN i.shipping_limit_date IS NOT NULL AND o.order_purchase_timestamp IS NOT NULL
        THEN EXTRACT(EPOCH FROM (i.shipping_limit_date - o.order_purchase_timestamp)) / 86400.0
        ELSE NULL
    END AS shipping_limit_days
FROM stg_order_items i
INNER JOIN stg_orders o
    ON i.order_id = o.order_id;

WITH payment_type_totals AS (
    SELECT
        order_id,
        payment_type,
        SUM(payment_value) AS type_value,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY SUM(payment_value) DESC, payment_type ASC
        ) AS rn
    FROM stg_payments
    GROUP BY order_id, payment_type
),
order_payment_totals AS (
    SELECT
        order_id,
        SUM(payment_value) AS payment_total,
        COUNT(*)::INTEGER AS payment_rows,
        MAX(payment_installments)::INTEGER AS max_installments,
        COUNT(DISTINCT payment_type)::INTEGER AS payment_methods_count
    FROM stg_payments
    GROUP BY order_id
)
INSERT INTO fact_order_payments (
    order_id,
    payment_total,
    payment_rows,
    max_installments,
    payment_methods_count,
    main_payment_type
)
SELECT
    opt.order_id,
    opt.payment_total,
    opt.payment_rows,
    opt.max_installments,
    opt.payment_methods_count,
    ptt.payment_type AS main_payment_type
FROM order_payment_totals opt
LEFT JOIN payment_type_totals ptt
    ON opt.order_id = ptt.order_id
   AND ptt.rn = 1;

CREATE INDEX idx_fact_orders_purchase_month ON fact_orders(purchase_month);
CREATE INDEX idx_fact_orders_customer_id ON fact_orders(customer_id);
CREATE INDEX idx_fact_order_items_order_id ON fact_order_items(order_id);
CREATE INDEX idx_fact_order_items_product_id ON fact_order_items(product_id);
CREATE INDEX idx_fact_order_items_seller_id ON fact_order_items(seller_id);
CREATE INDEX idx_fact_order_payments_main_type ON fact_order_payments(main_payment_type);
