# Diccionario inicial de KPIs

| KPI | Fórmula | Fuente |
|---|---|---|
| Ingreso total | SUM(price) | order_items |
| Órdenes | COUNT(DISTINCT order_id) | orders/items |
| Ticket promedio | SUM(price) / COUNT(DISTINCT order_id) | order_items |
| Flete total | SUM(freight_value) | order_items |
| Flete promedio | AVG(freight_value) | order_items |
| Tasa de entrega tardía | pedidos tardíos / pedidos entregados válidos | orders |
