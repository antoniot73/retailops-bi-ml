# Arquitectura — RetailOps BI

```text
archive.zip / Olist CSV
        ↓
src/extract.py
        ↓
src/transform.py
        ↓
src/validate.py
        ↓
src/load.py
        ↓
PostgreSQL / Neon
        ↓
staging → analytics → views → Streamlit
```

## Capas SQL

### Staging

Tablas crudas con tipos controlados:

```text
stg_orders
stg_order_items
stg_customers
stg_products
stg_payments
stg_sellers
stg_category_translation
```

### Analytics

Modelo dimensional básico:

```text
dim_customers
dim_products
dim_sellers
fact_orders
fact_order_items
fact_order_payments
```

### Views

Vistas de consumo para dashboard:

```text
vw_sales_summary
vw_sales_by_month
vw_sales_by_state
vw_sales_by_city
vw_sales_by_category
vw_freight_by_state
vw_delivery_performance
vw_payment_mix
vw_data_quality_summary
vw_outliers_price_freight
```

### ML

Base para predicción de riesgo de entrega tardía:

```text
vw_ml_training_dataset
ml_delivery_training_dataset
ml_model_metrics
ml_delivery_risk_scores
```
