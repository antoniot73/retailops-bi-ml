
# Fase 6B — Ajuste de errores ML Delivery Risk

Esta fase no corrige errores de ejecución. Corrige y documenta **errores predictivos** del modelo:

- falsos positivos;
- falsos negativos;
- umbral de decisión;
- utilidad del ranking Top-K;
- desempeño por banda de riesgo.

## Archivos agregados

```text
src/ml/analyze_model_errors.py
src/ml/run_ml_error_adjustment.py
```

## Comando de ejecución

Desde la raíz del proyecto:

```powershell
python src/ml/run_ml_error_adjustment.py
```

## Salidas generadas

```text
reports/ml_risk_band_error_analysis.csv
reports/ml_threshold_error_analysis.csv
reports/ml_topk_lift_analysis.csv
reports/ml_error_adjustment_summary.json
logs/ml_error_adjustment.log
```

## Tablas PostgreSQL generadas o reemplazadas

```text
ml_risk_band_error_analysis
ml_threshold_error_analysis
ml_topk_lift_analysis
ml_threshold_recommendations
```

## Cómo interpretar

### 1. Bandas de riesgo

La banda `high` debe tener mayor tasa real de entrega tardía que `medium` y `low`.
Si eso ocurre, el modelo sirve como ranking operativo aunque la precisión global sea baja.

### 2. Threshold

- Umbral bajo: más recall, más falsos positivos.
- Umbral alto: menos falsos positivos, menos recall.
- `max_f2`: recomendado cuando se quiere priorizar detección de retrasos.
- `max_f1`: recomendado cuando se busca equilibrio matemático.

### 3. Top-K

Para operación logística, Top-K suele ser más útil que clasificar todos los pedidos.

Ejemplo:

```text
Top 10% de pedidos por score:
- precision_at_k: proporción de retrasos reales dentro del Top 10%.
- recall_at_k: proporción de todos los retrasos capturada en ese Top 10%.
- lift_at_k: mejora frente a elegir pedidos al azar.
```

## Siguiente mejora opcional

Después de esta fase, se puede implementar:

```text
CalibratedClassifierCV
HistGradientBoostingClassifier
comparación de modelos
actualización visual del dashboard ML
```
