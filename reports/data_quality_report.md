# Reporte inicial de calidad de datos

| Control | Severidad | Estado | Valor | Detalle |
|---|---|---|---:|---|
| orders_duplicate_order_id | critical | PASS | 0 | Duplicados detectados con llave ['order_id'] |
| customers_duplicate_customer_id | critical | PASS | 0 | Duplicados detectados con llave ['customer_id'] |
| products_duplicate_product_id | critical | PASS | 0 | Duplicados detectados con llave ['product_id'] |
| sellers_duplicate_seller_id | critical | PASS | 0 | Duplicados detectados con llave ['seller_id'] |
| order_items_duplicate_order_item | critical | PASS | 0 | Duplicados detectados con llave ['order_id', 'order_item_id'] |
| payments_duplicate_payment_sequence | critical | PASS | 0 | Duplicados detectados con llave ['order_id', 'payment_sequential'] |
| negative_prices | critical | PASS | 0 | Valores negativos en order_items.price |
| negative_freight | critical | PASS | 0 | Valores negativos en order_items.freight_value |
| negative_payments | critical | PASS | 0 | Valores negativos en payments.payment_value |
| orders_without_items | warning | REVIEW | 775 | Órdenes que no tienen registros en order_items. |
| items_without_order | critical | PASS | 0 | order_id en items sin correspondencia en orders. |
| orders_without_payment | warning | REVIEW | 1 | Órdenes sin registros en payments. |
| payments_without_order | critical | PASS | 0 | order_id en payments sin correspondencia en orders. |
| orders_without_customer | critical | PASS | 0 | customer_id en orders sin correspondencia en customers. |
| items_without_product | critical | PASS | 0 | product_id en items sin correspondencia en products. |
| items_without_seller | critical | PASS | 0 | seller_id en items sin correspondencia en sellers. |
| delivered_orders_without_delivery_date | warning | REVIEW | 8 | Pedidos con status delivered pero sin fecha real de entrega. |
| delivered_before_purchase | critical | PASS | 0 | Entregas registradas antes de la compra. |
| carrier_before_approval | warning | REVIEW | 1359 | Fechas de salida a transportista antes de aprobación. |
| delivered_before_carrier | warning | REVIEW | 23 | Fechas de entrega al cliente antes de salida a transportista. |
| late_delivery_rate_percent | info | PASS | 8.11 | 7826 pedidos tardíos de 96470 entregados válidos. |
| products_without_category | warning | REVIEW | 610 | Productos sin categoría; se recomienda imputar como unknown. |