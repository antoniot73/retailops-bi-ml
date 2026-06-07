# RetailOps BI — Fase Dashboard Streamlit

## Objetivo

Construir la primera versión del dashboard conectado a PostgreSQL/Neon usando las vistas creadas por el pipeline ETL.

## Archivos agregados

```text
app/streamlit_app.py
app/utils/__init__.py
app/utils/db.py
app/utils/charts.py
app/utils/formatting.py
app/pages/1_Resumen_Ejecutivo.py
app/pages/2_Logistica.py
app/pages/3_Estadistica.py
app/pages/4_Calidad_Datos.py
app/pages/5_Prediccion_ML.py
```

## Ejecución local

Desde la raíz del proyecto:

```powershell
pip install streamlit plotly python-dotenv sqlalchemy pandas psycopg2-binary
streamlit run app/streamlit_app.py
```

## Dependencias de base de datos

El dashboard requiere que exista `.env` con:

```text
DATABASE_URL=postgresql://...
```

y que el pipeline ya haya creado las vistas:

```text
vw_sales_summary
vw_sales_by_month
vw_sales_by_state
vw_sales_by_category
vw_freight_by_state
vw_delivery_performance
vw_payment_mix
vw_data_quality_summary
vw_outliers_price_freight
vw_ml_training_dataset
```

## Despliegue posterior en Streamlit Cloud

En Streamlit Cloud configura el secreto:

```toml
DATABASE_URL = "postgresql://..."
```

No subas `.env` a GitHub.
