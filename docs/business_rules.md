# Reglas de negocio — RetailOps BI

## Ingreso

```text
Ingreso = SUM(fact_order_items.price)
```

No se usa `payment_value` como ingreso principal porque `payments` puede tener varias filas por orden.

## Flete

```text
Flete = SUM(fact_order_items.freight_value)
```

## Orden entregada

```text
order_status = 'delivered'
AND order_delivered_customer_date IS NOT NULL
```

## Entrega tardía

```text
order_delivered_customer_date > order_estimated_delivery_date
```

## Días de entrega

```text
actual_delivery_days =
(order_delivered_customer_date - order_purchase_timestamp) en días
```

## Ticket promedio

```text
AOV = SUM(price) / COUNT(DISTINCT order_id)
```

## Flete sobre precio

```text
freight_to_price_ratio = SUM(freight_value) / SUM(price)
```

## Grano de tablas

| Tabla | Grano |
|---|---|
| `fact_orders` | una fila por `order_id` |
| `fact_order_items` | una fila por `order_id + order_item_id` |
| `fact_order_payments` | una fila agregada por `order_id` |
| `dim_customers` | una fila por `customer_id` |
| `dim_products` | una fila por `product_id` |
| `dim_sellers` | una fila por `seller_id` |

## Regla crítica de integración

No se deben unir directamente `orders + order_items + payments` sin agregar pagos previamente por `order_id`, porque se pueden duplicar ingresos.
