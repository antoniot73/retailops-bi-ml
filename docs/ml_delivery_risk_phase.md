# Fase 6 — ML Delivery Risk

## Objetivo

Entrenar e integrar un modelo supervisado para estimar el riesgo de entrega tardía en pedidos de e-commerce.

## Flujo

```text
vw_ml_training_dataset
   ↓
src/ml/build_features.py
   ↓
ml_delivery_training_dataset
   ↓
src/ml/train_model.py
   ↓
models/late_delivery_model.joblib
reports/model_metrics.json
ml_model_metrics
   ↓
src/ml/predict_orders.py
   ↓
ml_delivery_risk_scores
   ↓
Streamlit: 5_Prediccion_ML.py
```

## Target

```text
late_delivery = 1 si order_delivered_customer_date > order_estimated_delivery_date
late_delivery = 0 en caso contrario
```

## Variables permitidas

El modelo usa variables conocidas antes de la entrega:

- precio total;
- flete total;
- ratio flete/precio;
- número de items;
- categoría principal;
- estado del cliente;
- estado del vendedor;
- método principal de pago;
- cuotas;
- días estimados;
- días hasta límite de envío;
- variables temporales de compra.

No usa `order_delivered_customer_date`, `actual_delivery_days`, `review_score` ni comentarios de reseñas para evitar fuga de información.

## Comandos

Instalar dependencias:

```bash
pip install scikit-learn joblib
pip freeze > requirements.txt
```

Ejecutar fase completa:

```bash
python src/ml/run_ml_pipeline.py
```

O paso a paso:

```bash
python src/ml/build_features.py
python src/ml/train_model.py
python src/ml/evaluate_model.py
python src/ml/predict_orders.py
```

## Salidas

```text
models/late_delivery_model.joblib
models/model_metadata.json
reports/model_metrics.json
reports/confusion_matrix.csv
reports/feature_importance.csv
ml_model_metrics
ml_delivery_risk_scores
```

## Dashboard

Después de ejecutar el pipeline ML, abrir:

```bash
streamlit run app/streamlit_app.py
```

La página `5_Prediccion_ML.py` mostrará métricas del modelo, distribución de probabilidades, riesgo por estado, riesgo por categoría y pedidos de alto riesgo.
