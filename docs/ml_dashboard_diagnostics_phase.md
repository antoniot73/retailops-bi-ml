# Fase 6C — Dashboard ML con diagnóstico de errores

Esta fase actualiza la página `5_Prediccion_ML.py` para mostrar el análisis generado por:

```bash
python src/ml/run_ml_error_adjustment.py
```

## Archivos que se deben copiar

```text
app/pages/5_Prediccion_ML.py
docs/ml_dashboard_diagnostics_phase.md
```

No reemplazar `.env`, `data/`, `src/config.py`, `src/ml/train_model.py`, `src/ml/predict_orders.py` ni las tablas SQL ya cargadas.

## Tablas consultadas por la página ML

```text
ml_risk_band_error_analysis
ml_threshold_error_analysis
ml_topk_lift_analysis
ml_threshold_recommendations
ml_delivery_risk_scores
ml_model_metrics
```

## Lectura recomendada del modelo

El modelo debe presentarse como priorizador operativo:

- El umbral actual conserva un equilibrio inicial.
- El umbral `max_f2` aumenta recall, pero introduce más falsos positivos.
- La estrategia `precision_floor_15` es prudente si se desea mantener una precisión mínima.
- El Top 10% de riesgo es la forma más clara de comunicar valor operativo, porque muestra lift frente a la tasa base.

## Comandos

```bash
python src/ml/run_ml_error_adjustment.py
streamlit run app/streamlit_app.py
```
