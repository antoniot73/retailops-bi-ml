# RetailOps BI — Inteligencia Comercial, Logística y Riesgo Predictivo para E-commerce

Proyecto end-to-end con datos públicos de Olist para demostrar integración tecnológica aplicada a analítica de negocio:

```text
CSV Olist → Python ETL → PostgreSQL/Neon → Vistas SQL → Streamlit → ML Delivery Risk
```

## Objetivo

Procesar datos reales de e-commerce, validar calidad, cargar una base PostgreSQL en la nube y publicar un dashboard con KPIs comerciales, logísticos, estadísticos, calidad de datos y una sección de Machine Learning para estimar riesgo de entrega tardía.

## Estado actual

Este repositorio inicia con la **Fase 1 y Fase 2**:

- estructura profesional del proyecto;
- lectura del `archive.zip`;
- perfilado automático de los 9 CSV;
- validaciones iniciales de calidad;
- generación de reportes en `reports/`;
- bitácora en `logs/`.

## Cómo ejecutar el primer diagnóstico del dataset

1. Crear entorno virtual:

```bash
python -m venv .venv
```

2. Activar entorno:

```bash
# Windows PowerShell
.venv\Scripts\Activate.ps1

# macOS/Linux
source .venv/bin/activate
```

3. Instalar dependencias:

```bash
pip install -r requirements.txt
```

4. Colocar el archivo:

```text
data/raw/archive.zip
```

5. Ejecutar diagnóstico inicial:

```bash
python src/run_data_assessment.py
```

## Reportes generados

```text
reports/data_profile.csv
reports/data_profile.md
reports/data_quality_report.csv
reports/data_quality_report.md
logs/data_assessment.log
```

## Dataset esperado

El archivo `archive.zip` debe contener el dataset de Olist con estos CSV:

```text
olist_orders_dataset.csv
olist_order_items_dataset.csv
olist_customers_dataset.csv
olist_products_dataset.csv
product_category_name_translation.csv
olist_order_payments_dataset.csv
olist_sellers_dataset.csv
olist_order_reviews_dataset.csv
olist_geolocation_dataset.csv
```

## Próxima fase

La siguiente fase será crear los scripts SQL de `staging` y `analytics`, cargar PostgreSQL/Neon y construir las vistas de KPIs.
