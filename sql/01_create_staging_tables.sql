-- ============================================================
-- RetailOps BI
-- 01_create_staging_tables.sql
--
-- Objetivo:
-- Crear tablas staging para cargar los CSV del dataset Olist
-- respetando la estructura de origen con tipos compatibles
-- con PostgreSQL.
--
-- Ejecución:
-- Este script se ejecuta antes de cargar datos desde Python.
-- ============================================================

DROP TABLE IF EXISTS stg_order_items CASCADE;
DROP TABLE IF EXISTS stg_order_payments CASCADE;
DROP TABLE IF EXISTS stg_payments CASCADE;
DROP TABLE IF EXISTS stg_orders CASCADE;
DROP TABLE IF EXISTS stg_customers CASCADE;
DROP TABLE IF EXISTS stg_products CASCADE;
DROP TABLE IF EXISTS stg_sellers CASCADE;
DROP TABLE IF EXISTS stg_category_translation CASCADE;

CREATE TABLE stg_orders (
    order_id VARCHAR(40) NOT NULL,
    customer_id VARCHAR(40) NOT NULL,
    order_status VARCHAR(30),
    order_purchase_timestamp TIMESTAMP,
    order_approved_at TIMESTAMP,
    order_delivered_carrier_date TIMESTAMP,
    order_delivered_customer_date TIMESTAMP,
    order_estimated_delivery_date TIMESTAMP
);

CREATE TABLE stg_order_items (
    order_id VARCHAR(40) NOT NULL,
    order_item_id INTEGER NOT NULL,
    product_id VARCHAR(40),
    seller_id VARCHAR(40),
    shipping_limit_date TIMESTAMP,
    price NUMERIC(14, 2),
    freight_value NUMERIC(14, 2)
);

CREATE TABLE stg_customers (
    customer_id VARCHAR(40) NOT NULL,
    customer_unique_id VARCHAR(40),
    customer_zip_code_prefix INTEGER,
    customer_city TEXT,
    customer_state VARCHAR(5)
);

CREATE TABLE stg_products (
    product_id VARCHAR(40) NOT NULL,
    product_category_name TEXT,
    product_name_lenght INTEGER,
    product_description_lenght INTEGER,
    product_photos_qty INTEGER,
    product_weight_g NUMERIC(14, 2),
    product_length_cm NUMERIC(14, 2),
    product_height_cm NUMERIC(14, 2),
    product_width_cm NUMERIC(14, 2)
);

CREATE TABLE stg_category_translation (
    product_category_name TEXT NOT NULL,
    product_category_name_english TEXT
);

CREATE TABLE stg_payments (
    order_id VARCHAR(40) NOT NULL,
    payment_sequential INTEGER NOT NULL,
    payment_type VARCHAR(40),
    payment_installments INTEGER,
    payment_value NUMERIC(14, 2)
);

CREATE TABLE stg_sellers (
    seller_id VARCHAR(40) NOT NULL,
    seller_zip_code_prefix INTEGER,
    seller_city TEXT,
    seller_state VARCHAR(5)
);

CREATE INDEX idx_stg_orders_order_id ON stg_orders(order_id);
CREATE INDEX idx_stg_orders_customer_id ON stg_orders(customer_id);
CREATE INDEX idx_stg_order_items_order_id ON stg_order_items(order_id);
CREATE INDEX idx_stg_order_items_product_id ON stg_order_items(product_id);
CREATE INDEX idx_stg_order_items_seller_id ON stg_order_items(seller_id);
CREATE INDEX idx_stg_customers_customer_id ON stg_customers(customer_id);
CREATE INDEX idx_stg_products_product_id ON stg_products(product_id);
CREATE INDEX idx_stg_payments_order_id ON stg_payments(order_id);
CREATE INDEX idx_stg_sellers_seller_id ON stg_sellers(seller_id);
