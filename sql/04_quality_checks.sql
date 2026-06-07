-- ============================================================
-- RetailOps BI
-- 04_quality_checks.sql
--
-- Objetivo:
-- Crear una vista de controles de calidad consultable desde
-- Streamlit. Los resultados sirven para auditoría y validación.
-- ============================================================

DROP VIEW IF EXISTS vw_data_quality_summary CASCADE;

CREATE VIEW vw_data_quality_summary AS
SELECT
    'orders_duplicate_order_id' AS check_name,
    'critical' AS severity,
    COUNT(*)::NUMERIC AS value,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END AS status
FROM (
    SELECT order_id
    FROM stg_orders
    GROUP BY order_id
    HAVING COUNT(*) > 1
) x

UNION ALL
SELECT
    'customers_duplicate_customer_id',
    'critical',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM (
    SELECT customer_id
    FROM stg_customers
    GROUP BY customer_id
    HAVING COUNT(*) > 1
) x

UNION ALL
SELECT
    'products_duplicate_product_id',
    'critical',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM (
    SELECT product_id
    FROM stg_products
    GROUP BY product_id
    HAVING COUNT(*) > 1
) x

UNION ALL
SELECT
    'sellers_duplicate_seller_id',
    'critical',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM (
    SELECT seller_id
    FROM stg_sellers
    GROUP BY seller_id
    HAVING COUNT(*) > 1
) x

UNION ALL
SELECT
    'order_items_duplicate_order_item',
    'critical',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM (
    SELECT order_id, order_item_id
    FROM stg_order_items
    GROUP BY order_id, order_item_id
    HAVING COUNT(*) > 1
) x

UNION ALL
SELECT
    'payments_duplicate_payment_sequence',
    'critical',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM (
    SELECT order_id, payment_sequential
    FROM stg_payments
    GROUP BY order_id, payment_sequential
    HAVING COUNT(*) > 1
) x

UNION ALL
SELECT
    'negative_prices',
    'critical',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_order_items
WHERE price < 0

UNION ALL
SELECT
    'negative_freight',
    'critical',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_order_items
WHERE freight_value < 0

UNION ALL
SELECT
    'negative_payments',
    'critical',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_payments
WHERE payment_value < 0

UNION ALL
SELECT
    'orders_without_items',
    'warning',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'REVIEW' END
FROM stg_orders o
LEFT JOIN stg_order_items i
    ON o.order_id = i.order_id
WHERE i.order_id IS NULL

UNION ALL
SELECT
    'items_without_order',
    'critical',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_order_items i
LEFT JOIN stg_orders o
    ON i.order_id = o.order_id
WHERE o.order_id IS NULL

UNION ALL
SELECT
    'orders_without_payment',
    'warning',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'REVIEW' END
FROM stg_orders o
LEFT JOIN stg_payments p
    ON o.order_id = p.order_id
WHERE p.order_id IS NULL

UNION ALL
SELECT
    'payments_without_order',
    'critical',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_payments p
LEFT JOIN stg_orders o
    ON p.order_id = o.order_id
WHERE o.order_id IS NULL

UNION ALL
SELECT
    'orders_without_customer',
    'critical',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_orders o
LEFT JOIN stg_customers c
    ON o.customer_id = c.customer_id
WHERE c.customer_id IS NULL

UNION ALL
SELECT
    'items_without_product',
    'critical',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_order_items i
LEFT JOIN stg_products p
    ON i.product_id = p.product_id
WHERE p.product_id IS NULL

UNION ALL
SELECT
    'items_without_seller',
    'critical',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_order_items i
LEFT JOIN stg_sellers s
    ON i.seller_id = s.seller_id
WHERE s.seller_id IS NULL

UNION ALL
SELECT
    'delivered_orders_without_delivery_date',
    'warning',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'REVIEW' END
FROM stg_orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NULL

UNION ALL
SELECT
    'delivered_before_purchase',
    'critical',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END
FROM stg_orders
WHERE order_delivered_customer_date IS NOT NULL
  AND order_purchase_timestamp IS NOT NULL
  AND order_delivered_customer_date < order_purchase_timestamp

UNION ALL
SELECT
    'carrier_before_approval',
    'warning',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'REVIEW' END
FROM stg_orders
WHERE order_delivered_carrier_date IS NOT NULL
  AND order_approved_at IS NOT NULL
  AND order_delivered_carrier_date < order_approved_at

UNION ALL
SELECT
    'delivered_before_carrier',
    'warning',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'REVIEW' END
FROM stg_orders
WHERE order_delivered_customer_date IS NOT NULL
  AND order_delivered_carrier_date IS NOT NULL
  AND order_delivered_customer_date < order_delivered_carrier_date

UNION ALL
SELECT
    'products_without_category',
    'warning',
    COUNT(*)::NUMERIC,
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'REVIEW' END
FROM stg_products
WHERE product_category_name IS NULL
   OR TRIM(product_category_name) = ''

UNION ALL
SELECT
    'late_delivery_rate_percent',
    'info',
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE order_delivered_customer_date > order_estimated_delivery_date
        ) / NULLIF(
            COUNT(*) FILTER (
                WHERE order_status = 'delivered'
                  AND order_delivered_customer_date IS NOT NULL
                  AND order_estimated_delivery_date IS NOT NULL
            ),
            0
        ),
        2
    )::NUMERIC AS value,
    'INFO' AS status
FROM stg_orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL
  AND order_estimated_delivery_date IS NOT NULL;
