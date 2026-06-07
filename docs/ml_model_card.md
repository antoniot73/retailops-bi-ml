# Model Card — ML Delivery Risk

## Objetivo

Estimar la probabilidad de que un pedido sea entregado después de la fecha estimada.

## Tipo de problema

Clasificación binaria supervisada.

## Target

```text
late_delivery = 1 si order_delivered_customer_date > order_estimated_delivery_date
late_delivery = 0 en caso contrario
```

## Modelo MVP

```text
LogisticRegression(class_weight="balanced")
```

## Variables prohibidas por fuga de información

- order_delivered_customer_date
- actual_delivery_days
- late_delivery
- review_score
- review_comment_message
- review_creation_date
- order_status como predictor
