-- ============================================================
-- RetailOps BI
-- 03_create_views.sql
--
-- Objetivo:
-- Crear vistas analíticas para Streamlit y análisis ejecutivo.
-- ============================================================

DROP VIEW IF EXISTS vw_sales_summary CASCADE;
DROP VIEW IF EXISTS vw_sales_by_month CASCADE;
DROP VIEW IF EXISTS vw_sales_by_state CASCADE;
DROP VIEW IF EXISTS vw_sales_by_city CASCADE;
DROP VIEW IF EXISTS vw_sales_by_category CASCADE;
DROP VIEW IF EXISTS vw_freight_by_state CASCADE;
DROP VIEW IF EXISTS vw_delivery_performance CASCADE;
DROP VIEW IF EXISTS vw_payment_mix CASCADE;
DROP VIEW IF EXISTS vw_outliers_price_freight CASCADE;

CREATE VIEW vw_sales_summary AS
WITH sales AS (
    SELECT
        COALESCE(SUM(price), 0) AS total_revenue,
        COALESCE(SUM(freight_value), 0) AS total_freight,
        COUNT(*) AS total_items,
        COUNT(DISTINCT order_id) AS orders_with_items,
        CASE
            WHEN COUNT(DISTINCT order_id) > 0 THEN COALESCE(SUM(price), 0) / COUNT(DISTINCT order_id)
            ELSE 0
        END AS avg_order_value,
        AVG(price) AS avg_item_price,
        AVG(freight_value) AS avg_item_freight
    FROM fact_order_items
),
orders AS (
    SELECT
        COUNT(*) AS total_orders,
        COUNT(*) FILTER (WHERE is_delivered) AS delivered_orders,
        COUNT(*) FILTER (WHERE is_late_delivery) AS late_delivered_orders,
        AVG(actual_delivery_days) FILTER (WHERE is_delivered) AS avg_delivery_days,
        PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY actual_delivery_days)
            FILTER (WHERE is_delivered AND actual_delivery_days IS NOT NULL) AS median_delivery_days
    FROM fact_orders
)
SELECT
    s.total_revenue,
    s.total_freight,
    s.total_items,
    s.orders_with_items,
    o.total_orders,
    o.delivered_orders,
    o.late_delivered_orders,
    s.avg_order_value,
    s.avg_item_price,
    s.avg_item_freight,
    o.avg_delivery_days,
    o.median_delivery_days,
    CASE
        WHEN o.delivered_orders > 0 THEN o.late_delivered_orders::NUMERIC / o.delivered_orders
        ELSE NULL
    END AS late_delivery_rate
FROM sales s
CROSS JOIN orders o;

CREATE VIEW vw_sales_by_month AS
SELECT
    o.purchase_month,
    COUNT(DISTINCT o.order_id) AS order_count,
    COUNT(i.order_item_id) AS item_count,
    SUM(i.price) AS total_revenue,
    SUM(i.freight_value) AS total_freight,
    CASE
        WHEN COUNT(DISTINCT o.order_id) > 0 THEN SUM(i.price) / COUNT(DISTINCT o.order_id)
        ELSE NULL
    END AS avg_order_value,
    AVG(i.price) AS avg_item_price,
    AVG(i.freight_value) AS avg_item_freight,
    COUNT(DISTINCT o.order_id) FILTER (WHERE o.is_late_delivery) AS late_orders
FROM fact_orders o
INNER JOIN fact_order_items i
    ON o.order_id = i.order_id
GROUP BY o.purchase_month;

CREATE VIEW vw_sales_by_state AS
SELECT
    c.customer_state,
    COUNT(DISTINCT o.order_id) AS order_count,
    COUNT(i.order_item_id) AS item_count,
    SUM(i.price) AS total_revenue,
    SUM(i.freight_value) AS total_freight,
    CASE
        WHEN COUNT(DISTINCT o.order_id) > 0 THEN SUM(i.price) / COUNT(DISTINCT o.order_id)
        ELSE NULL
    END AS avg_order_value
FROM fact_orders o
INNER JOIN dim_customers c
    ON o.customer_id = c.customer_id
INNER JOIN fact_order_items i
    ON o.order_id = i.order_id
GROUP BY c.customer_state;

CREATE VIEW vw_sales_by_city AS
SELECT
    c.customer_state,
    c.customer_city,
    COUNT(DISTINCT o.order_id) AS order_count,
    COUNT(i.order_item_id) AS item_count,
    SUM(i.price) AS total_revenue,
    SUM(i.freight_value) AS total_freight,
    CASE
        WHEN COUNT(DISTINCT o.order_id) > 0 THEN SUM(i.price) / COUNT(DISTINCT o.order_id)
        ELSE NULL
    END AS avg_order_value
FROM fact_orders o
INNER JOIN dim_customers c
    ON o.customer_id = c.customer_id
INNER JOIN fact_order_items i
    ON o.order_id = i.order_id
GROUP BY c.customer_state, c.customer_city;

CREATE VIEW vw_sales_by_category AS
SELECT
    p.product_category_standard,
    COUNT(DISTINCT i.order_id) AS order_count,
    COUNT(i.order_item_id) AS item_count,
    SUM(i.price) AS total_revenue,
    SUM(i.freight_value) AS total_freight,
    CASE
        WHEN COUNT(DISTINCT i.order_id) > 0 THEN SUM(i.price) / COUNT(DISTINCT i.order_id)
        ELSE NULL
    END AS avg_order_value,
    AVG(i.price) AS avg_item_price,
    AVG(i.freight_value) AS avg_item_freight
FROM fact_order_items i
INNER JOIN dim_products p
    ON i.product_id = p.product_id
GROUP BY p.product_category_standard;

CREATE VIEW vw_freight_by_state AS
SELECT
    c.customer_state,
    COUNT(DISTINCT o.order_id) AS order_count,
    SUM(i.price) AS total_revenue,
    SUM(i.freight_value) AS total_freight,
    AVG(i.freight_value) AS avg_item_freight,
    CASE
        WHEN SUM(i.price) > 0 THEN SUM(i.freight_value) / SUM(i.price)
        ELSE NULL
    END AS freight_to_price_ratio
FROM fact_orders o
INNER JOIN dim_customers c
    ON o.customer_id = c.customer_id
INNER JOIN fact_order_items i
    ON o.order_id = i.order_id
GROUP BY c.customer_state;

CREATE VIEW vw_delivery_performance AS
SELECT
    c.customer_state,
    COUNT(*) AS total_orders,
    COUNT(*) FILTER (WHERE o.is_delivered) AS delivered_orders,
    COUNT(*) FILTER (WHERE o.is_late_delivery) AS late_orders,
    CASE
        WHEN COUNT(*) FILTER (WHERE o.is_delivered) > 0
        THEN COUNT(*) FILTER (WHERE o.is_late_delivery)::NUMERIC
             / COUNT(*) FILTER (WHERE o.is_delivered)
        ELSE NULL
    END AS late_delivery_rate,
    AVG(o.actual_delivery_days) FILTER (WHERE o.is_delivered) AS avg_delivery_days,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY o.actual_delivery_days)
        FILTER (WHERE o.is_delivered AND o.actual_delivery_days IS NOT NULL) AS median_delivery_days,
    AVG(o.estimated_delivery_days) FILTER (WHERE o.is_delivered) AS avg_estimated_delivery_days,
    AVG(o.delay_days) FILTER (WHERE o.is_late_delivery) AS avg_delay_days_when_late
FROM fact_orders o
INNER JOIN dim_customers c
    ON o.customer_id = c.customer_id
GROUP BY c.customer_state;

CREATE VIEW vw_payment_mix AS
SELECT
    COALESCE(main_payment_type, 'unknown') AS payment_type,
    COUNT(*) AS order_count,
    SUM(payment_total) AS payment_total,
    AVG(payment_total) AS avg_payment_total,
    AVG(max_installments) AS avg_max_installments
FROM fact_order_payments
GROUP BY COALESCE(main_payment_type, 'unknown');

CREATE VIEW vw_outliers_price_freight AS
WITH stats AS (
    SELECT
        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY price) AS price_q1,
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY price) AS price_q3,
        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY freight_value) AS freight_q1,
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY freight_value) AS freight_q3
    FROM fact_order_items
    WHERE price IS NOT NULL
      AND freight_value IS NOT NULL
),
limits AS (
    SELECT
        price_q1,
        price_q3,
        price_q3 - price_q1 AS price_iqr,
        freight_q1,
        freight_q3,
        freight_q3 - freight_q1 AS freight_iqr
    FROM stats
)
SELECT
    i.order_id,
    i.order_item_id,
    i.product_id,
    i.seller_id,
    i.price,
    i.freight_value,
    l.price_q1,
    l.price_q3,
    l.price_iqr,
    l.freight_q1,
    l.freight_q3,
    l.freight_iqr,
    CASE
        WHEN i.price < l.price_q1 - 1.5 * l.price_iqr
          OR i.price > l.price_q3 + 1.5 * l.price_iqr
        THEN TRUE ELSE FALSE
    END AS is_price_outlier,
    CASE
        WHEN i.freight_value < l.freight_q1 - 1.5 * l.freight_iqr
          OR i.freight_value > l.freight_q3 + 1.5 * l.freight_iqr
        THEN TRUE ELSE FALSE
    END AS is_freight_outlier
FROM fact_order_items i
CROSS JOIN limits l;
