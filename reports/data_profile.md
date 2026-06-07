# Perfil inicial del dataset Olist

| Tabla | Archivo | Filas | Columnas | Llave candidata | Duplicados llave | Nulos totales |
|---|---|---:|---:|---|---:|---:|
| orders | olist_orders_dataset.csv | 99441 | 8 | order_id | 0 | 4908 |
| order_items | olist_order_items_dataset.csv | 112650 | 7 | order_id, order_item_id | 0 | 0 |
| customers | olist_customers_dataset.csv | 99441 | 5 | customer_id | 0 | 0 |
| products | olist_products_dataset.csv | 32951 | 9 | product_id | 0 | 2448 |
| category_translation | product_category_name_translation.csv | 71 | 2 | product_category_name | 0 | 0 |
| payments | olist_order_payments_dataset.csv | 103886 | 5 | order_id, payment_sequential | 0 | 0 |
| sellers | olist_sellers_dataset.csv | 3095 | 4 | seller_id | 0 | 0 |
| reviews | olist_order_reviews_dataset.csv | 99224 | 7 | review_id | 814 | 145903 |
| geolocation | olist_geolocation_dataset.csv | 1000163 | 5 | geolocation_zip_code_prefix, geolocation_lat, geolocation_lng | 280009 | 0 |

## Resumen de nulos y fechas

### orders

- Archivo: `olist_orders_dataset.csv`
- Nulos: order_delivered_customer_date: 2965; order_delivered_carrier_date: 1783; order_approved_at: 160
- Rangos de fechas: order_purchase_timestamp: 2016-09-04 a 2018-10-17; order_delivered_carrier_date: 2016-10-08 a 2018-09-11; order_delivered_customer_date: 2016-10-11 a 2018-10-17; order_estimated_delivery_date: 2016-09-30 a 2018-11-12

### order_items

- Archivo: `olist_order_items_dataset.csv`
- Nulos: sin nulos
- Rangos de fechas: shipping_limit_date: 2016-09-19 a 2020-04-09

### customers

- Archivo: `olist_customers_dataset.csv`
- Nulos: sin nulos
- Rangos de fechas: no aplica

### products

- Archivo: `olist_products_dataset.csv`
- Nulos: product_category_name: 610; product_name_lenght: 610; product_description_lenght: 610; product_photos_qty: 610; product_weight_g: 2; product_length_cm: 2; product_height_cm: 2; product_width_cm: 2
- Rangos de fechas: no aplica

### category_translation

- Archivo: `product_category_name_translation.csv`
- Nulos: sin nulos
- Rangos de fechas: no aplica

### payments

- Archivo: `olist_order_payments_dataset.csv`
- Nulos: sin nulos
- Rangos de fechas: no aplica

### sellers

- Archivo: `olist_sellers_dataset.csv`
- Nulos: sin nulos
- Rangos de fechas: no aplica

### reviews

- Archivo: `olist_order_reviews_dataset.csv`
- Nulos: review_comment_title: 87656; review_comment_message: 58247
- Rangos de fechas: review_creation_date: 2016-10-02 a 2018-08-31; review_answer_timestamp: 2016-10-07 a 2018-10-29

### geolocation

- Archivo: `olist_geolocation_dataset.csv`
- Nulos: sin nulos
- Rangos de fechas: no aplica
