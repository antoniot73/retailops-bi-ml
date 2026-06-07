-- ============================================================
-- RetailOps BI
-- 05_ml_tables.sql
--
-- Objetivo:
-- Preparar tablas y vista de features para la futura sección
-- ML Delivery Risk: predicción de entrega tardía.
-- ============================================================

DROP VIEW IF EXISTS vw_ml_training_dataset CASCADE;
DROP VIEW IF EXISTS vw_ml_model_metrics_latest CASCADE;
DROP VIEW IF EXISTS vw_ml_high_risk_orders CASCADE;
DROP VIEW IF EXISTS vw_ml_risk_by_category CASCADE;
DROP VIEW IF EXISTS vw_ml_risk_by_state CASCADE;
DROP VIEW IF EXISTS vw_ml_risk_summary CASCADE;

CREATE TABLE IF NOT EXISTS ml_delivery_training_dataset (
    order_id VARCHAR(40) PRIMARY KEY,
    purchase_timestamp TIMESTAMP,
    customer_state VARCHAR(5),
    seller_state VARCHAR(5),
    main_category TEXT,
    total_price NUMERIC(14, 2),
    total_freight NUMERIC(14, 2),
    freight_ratio NUMERIC(18, 6),
    item_count INTEGER,
    product_count INTEGER,
    seller_count INTEGER,
    product_weight_g_mean NUMERIC(14, 2),
    product_volume_cm3_mean NUMERIC(18, 2),
    payment_total NUMERIC(14, 2),
    max_installments INTEGER,
    payment_rows INTEGER,
    main_payment_type VARCHAR(40),
    estimated_days NUMERIC(14, 4),
    shipping_limit_days NUMERIC(14, 4),
    purchase_month INTEGER,
    purchase_dayofweek INTEGER,
    purchase_hour INTEGER,
    purchase_quarter INTEGER,
    late_delivery INTEGER
);

CREATE TABLE IF NOT EXISTS ml_model_metrics (
    model_version VARCHAR(80) PRIMARY KEY,
    trained_at TIMESTAMP NOT NULL,
    target_name VARCHAR(80) NOT NULL,
    train_rows INTEGER,
    test_rows INTEGER,
    positive_rate_train NUMERIC(18, 6),
    positive_rate_test NUMERIC(18, 6),
    roc_auc NUMERIC(18, 6),
    average_precision NUMERIC(18, 6),
    precision_score NUMERIC(18, 6),
    recall_score NUMERIC(18, 6),
    f1_score NUMERIC(18, 6),
    threshold NUMERIC(18, 6),
    notes TEXT
);

CREATE TABLE IF NOT EXISTS ml_delivery_risk_scores (
    order_id VARCHAR(40) PRIMARY KEY REFERENCES fact_orders(order_id),
    model_version VARCHAR(80),
    prediction_timestamp TIMESTAMP NOT NULL,
    probability_late NUMERIC(18, 6),
    risk_band VARCHAR(20),
    customer_state VARCHAR(5),
    seller_state VARCHAR(5),
    main_category TEXT,
    total_price NUMERIC(14, 2),
    total_freight NUMERIC(14, 2),
    estimated_days NUMERIC(14, 4)
);

CREATE VIEW vw_ml_training_dataset AS
WITH item_features AS (
    SELECT
        i.order_id,
        SUM(i.price) AS total_price,
        SUM(i.freight_value) AS total_freight,
        CASE WHEN SUM(i.price) > 0 THEN SUM(i.freight_value) / SUM(i.price) ELSE NULL END AS freight_ratio,
        COUNT(*)::INTEGER AS item_count,
        COUNT(DISTINCT i.product_id)::INTEGER AS product_count,
        COUNT(DISTINCT i.seller_id)::INTEGER AS seller_count,
        AVG(p.product_weight_g) AS product_weight_g_mean,
        AVG(p.product_volume_cm3) AS product_volume_cm3_mean,
        MIN(s.seller_state) AS seller_state,
        MIN(p.product_category_standard) AS main_category,
        AVG(i.shipping_limit_days) AS shipping_limit_days
    FROM fact_order_items i
    LEFT JOIN dim_products p
        ON i.product_id = p.product_id
    LEFT JOIN dim_sellers s
        ON i.seller_id = s.seller_id
    GROUP BY i.order_id
)
SELECT
    o.order_id,
    o.order_purchase_timestamp AS purchase_timestamp,
    c.customer_state,
    f.seller_state,
    COALESCE(f.main_category, 'unknown') AS main_category,
    f.total_price,
    f.total_freight,
    f.freight_ratio,
    f.item_count,
    f.product_count,
    f.seller_count,
    f.product_weight_g_mean,
    f.product_volume_cm3_mean,
    pay.payment_total,
    pay.max_installments,
    pay.payment_rows,
    COALESCE(pay.main_payment_type, 'unknown') AS main_payment_type,
    o.estimated_delivery_days AS estimated_days,
    f.shipping_limit_days,
    EXTRACT(MONTH FROM o.order_purchase_timestamp)::INTEGER AS purchase_month,
    o.purchase_dayofweek,
    o.purchase_hour,
    o.purchase_quarter,
    CASE WHEN o.is_late_delivery THEN 1 ELSE 0 END AS late_delivery
FROM fact_orders o
INNER JOIN dim_customers c
    ON o.customer_id = c.customer_id
INNER JOIN item_features f
    ON o.order_id = f.order_id
LEFT JOIN fact_order_payments pay
    ON o.order_id = pay.order_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.order_estimated_delivery_date IS NOT NULL;

CREATE VIEW vw_ml_risk_summary AS
SELECT
    COUNT(*) AS scored_orders,
    AVG(probability_late) AS avg_probability_late,
    COUNT(*) FILTER (WHERE risk_band = 'alto') AS high_risk_orders,
    COUNT(*) FILTER (WHERE risk_band = 'medio') AS medium_risk_orders,
    COUNT(*) FILTER (WHERE risk_band = 'bajo') AS low_risk_orders
FROM ml_delivery_risk_scores;

CREATE VIEW vw_ml_risk_by_state AS
SELECT
    customer_state,
    COUNT(*) AS scored_orders,
    AVG(probability_late) AS avg_probability_late,
    COUNT(*) FILTER (WHERE risk_band = 'alto') AS high_risk_orders
FROM ml_delivery_risk_scores
GROUP BY customer_state;

CREATE VIEW vw_ml_risk_by_category AS
SELECT
    main_category,
    COUNT(*) AS scored_orders,
    AVG(probability_late) AS avg_probability_late,
    COUNT(*) FILTER (WHERE risk_band = 'alto') AS high_risk_orders
FROM ml_delivery_risk_scores
GROUP BY main_category;

CREATE VIEW vw_ml_high_risk_orders AS
SELECT
    order_id,
    model_version,
    prediction_timestamp,
    probability_late,
    risk_band,
    customer_state,
    seller_state,
    main_category,
    total_price,
    total_freight,
    estimated_days
FROM ml_delivery_risk_scores
WHERE risk_band = 'alto'
ORDER BY probability_late DESC;

CREATE VIEW vw_ml_model_metrics_latest AS
SELECT *
FROM ml_model_metrics
ORDER BY trained_at DESC
LIMIT 1;
