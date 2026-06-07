# RetailOps BI ML

**Sistema end-to-end de inteligencia comercial, logística, calidad de datos y riesgo predictivo para e-commerce.**

Repositorio: [antoniot73/retailops-bi-ml](https://github.com/antoniot73/retailops-bi-ml)

---

## Autor

**Antonio Nicolás Toro González**  
**Maestría en Inteligencia Artificial para la Transformación Digital**

---

## Descripción del proyecto

**RetailOps BI ML** es una solución end-to-end de analítica de datos para e-commerce. La aplicación integra un pipeline ETL en Python, una base PostgreSQL en Neon, vistas SQL de negocio, un dashboard interactivo en Streamlit y una sección de Machine Learning para estimar riesgo de entrega tardía.

El objetivo es demostrar cómo una organización puede transformar datos operativos dispersos en una herramienta de toma de decisiones. La app permite analizar ventas, órdenes, ticket promedio, costos de flete, desempeño logístico, calidad de datos y riesgo predictivo por pedido, estado y categoría.

La solución no consulta archivos CSV directamente desde la interfaz: los datos son procesados por un pipeline Python, validados, cargados a PostgreSQL/Neon y consultados desde vistas SQL diseñadas para análisis BI y Machine Learning.

---

## Origen del dataset

El dataset utilizado es **Brazilian E-Commerce Public Dataset by Olist**, publicado en Kaggle.

Este conjunto contiene información histórica de órdenes de e-commerce realizadas en Brasil entre 2016 y 2018. Incluye tablas relacionadas con pedidos, clientes, productos, pagos, vendedores, fletes, ubicación y reseñas.

Fuente: [Brazilian E-Commerce Public Dataset by Olist - Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

Para este MVP se integran principalmente las siguientes tablas:

| Tabla | Uso |
|---|---|
| `olist_orders_dataset.csv` | Pedidos, estatus y fechas de compra/entrega |
| `olist_order_items_dataset.csv` | Items vendidos, precios, flete y vendedores |
| `olist_customers_dataset.csv` | Clientes, ciudades y estados |
| `olist_products_dataset.csv` | Productos, categorías y dimensiones |
| `product_category_name_translation.csv` | Traducción de categorías |
| `olist_order_payments_dataset.csv` | Tipo de pago, cuotas y monto pagado |
| `olist_sellers_dataset.csv` | Vendedores, ciudad y estado |

---

## Propósito de negocio

El proyecto responde preguntas como:

- ¿Cuánto se vende y cómo evoluciona el ingreso en el tiempo?
- ¿Qué estados y ciudades concentran mayor demanda?
- ¿Qué categorías generan más ventas?
- ¿Cómo se comportan los costos de flete?
- ¿Qué estados presentan mayor tasa de entrega tardía?
- ¿Qué problemas de calidad de datos deben monitorearse?
- ¿Qué pedidos presentan mayor riesgo operativo de entrega tardía?

---

## Arquitectura implementada

```text
Olist CSV / archive.zip
   ↓
Python ETL estructurado
   ↓
PostgreSQL / Neon
   ↓
Tablas staging + analytics
   ↓
Vistas SQL BI + ML
   ↓
Streamlit Dashboard
   ↓
Machine Learning Delivery Risk
```

---

## Stack tecnológico

| Capa | Tecnología |
|---|---|
| Lenguaje principal | Python |
| Procesamiento de datos | pandas |
| Base de datos | PostgreSQL en Neon |
| Conexión SQL | SQLAlchemy, psycopg2-binary |
| Dashboard | Streamlit |
| Visualización | Plotly |
| Machine Learning | scikit-learn, joblib |
| Configuración segura | `.env`, Streamlit Secrets |
| Versionamiento | Git, GitHub |

---

## Componentes principales

### 1. ETL Python

El pipeline realiza:

1. Lectura de archivos CSV desde `archive.zip`.
2. Transformación de tipos de datos.
3. Conversión de fechas.
4. Validaciones de calidad.
5. Carga a PostgreSQL/Neon.
6. Creación de tablas analíticas.
7. Creación de vistas SQL para BI y ML.
8. Registro de eventos mediante logging.

Comando principal:

```bash
python src/run_pipeline.py
```

---

### 2. Modelo SQL

El proyecto usa dos capas principales.

#### Capa staging

Tablas crudas cargadas desde CSV:

```text
stg_orders
stg_order_items
stg_customers
stg_products
stg_category_translation
stg_payments
stg_sellers
```

#### Capa analytics

Tablas limpias y modeladas:

```text
dim_customers
dim_products
dim_sellers
fact_orders
fact_order_items
fact_order_payments
```

#### Vistas BI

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

#### Vistas y tablas ML

```text
vw_ml_training_dataset
ml_delivery_training_dataset
ml_model_metrics
ml_delivery_risk_scores
ml_risk_band_error_analysis
ml_threshold_error_analysis
ml_topk_lift_analysis
ml_threshold_recommendations
```

---

## Dashboard Streamlit

La aplicación se ejecuta con:

```bash
streamlit run app/streamlit_app.py
```

Páginas incluidas:

| Página | Contenido |
|---|---|
| Portada | Descripción, origen del dataset, arquitectura y KPIs generales |
| Resumen Ejecutivo | Ventas mensuales, KPIs, estados, categorías y pagos |
| Logística | Flete, tiempos de entrega y retrasos por estado |
| Estadística Descriptiva | Histogramas, boxplots, dispersión y outliers |
| Calidad de Datos | Validaciones críticas y advertencias del pipeline |
| Predicción ML | Métricas del modelo, riesgo por pedido, diagnóstico de errores y Top-K operativo |

---

## Indicadores principales

Resultados obtenidos después de cargar el dataset en PostgreSQL/Neon:

| Indicador | Valor |
|---|---:|
| Órdenes totales | 99,441 |
| Órdenes entregadas válidas | 96,470 |
| Items vendidos | 112,650 |
| Registros de pagos | 103,886 |
| Clientes | 99,441 |
| Productos | 32,951 |
| Vendedores | 3,095 |
| Tasa de entrega tardía | 8.11% |

---

## Calidad de datos

El pipeline ejecuta validaciones antes de cargar datos a PostgreSQL.

Validaciones críticas con resultado correcto:

| Validación | Resultado |
|---|---:|
| Duplicados en `orders.order_id` | 0 |
| Duplicados en `customers.customer_id` | 0 |
| Duplicados en `products.product_id` | 0 |
| Duplicados en `sellers.seller_id` | 0 |
| Precios negativos | 0 |
| Fletes negativos | 0 |
| Pagos negativos | 0 |
| Items sin orden asociada | 0 |
| Pagos sin orden asociada | 0 |

Advertencias útiles para monitoreo:

| Advertencia | Valor |
|---|---:|
| Órdenes sin items | 775 |
| Órdenes sin pago | 1 |
| Órdenes entregadas sin fecha de entrega | 8 |
| Eventos con transportista antes de aprobación | 1,359 |
| Entregas antes de fecha de salida a transportista | 23 |
| Productos sin categoría | 610 |

Estas advertencias no bloquean el proyecto; se muestran en el dashboard como parte del módulo de **Calidad de Datos**.

---

## Machine Learning: Delivery Risk

El proyecto incorpora una sección predictiva para estimar riesgo de entrega tardía.

### Objetivo del modelo

Predecir si una orden tiene riesgo de entregarse después de la fecha estimada.

Variable objetivo:

```text
late_delivery = 1 si order_delivered_customer_date > order_estimated_delivery_date
late_delivery = 0 en caso contrario
```

### Dataset ML

| Métrica | Valor |
|---|---:|
| Registros modelables | 96,470 |
| Entregas tardías reales | 7,826 |
| Tasa base tardía | 8.11% |

### Modelo inicial

```text
LogisticRegression(class_weight="balanced")
```

### Métricas de evaluación

| Métrica | Valor |
|---|---:|
| ROC-AUC | 0.7045 |
| Average Precision | 0.1083 |
| Precision | 0.1007 |
| Recall | 0.6004 |
| F1 | 0.1725 |
| Threshold inicial | 0.5519 |

El modelo no se presenta como un clasificador perfecto, sino como un **ranking operativo de priorización**.

### Diagnóstico Top-K operativo

| Segmento | Órdenes | Precision | Recall | Lift |
|---|---:|---:|---:|---:|
| Top 5% de riesgo | 4,824 | 26.29% | 16.20% | 3.24x |
| Top 10% de riesgo | 9,647 | 21.89% | 26.99% | 2.70x |
| Top 20% de riesgo | 19,294 | 18.09% | 44.59% | 2.23x |
| Top 30% de riesgo | 28,941 | 15.86% | 58.66% | 1.96x |

Interpretación ejecutiva:

> El modelo permite priorizar el 10% de pedidos con mayor riesgo, donde la concentración de entregas tardías es aproximadamente 2.7 veces superior a la tasa base.

---

## Estructura del repositorio

```text
retailops-bi-ml/
│
├── app/
│   ├── streamlit_app.py
│   ├── pages/
│   │   ├── 1_Resumen_Ejecutivo.py
│   │   ├── 2_Logistica.py
│   │   ├── 3_Estadistica.py
│   │   ├── 4_Calidad_Datos.py
│   │   └── 5_Prediccion_ML.py
│   └── utils/
│       ├── db.py
│       ├── charts.py
│       └── formatting.py
│
├── src/
│   ├── config.py
│   ├── extract.py
│   ├── transform.py
│   ├── validate.py
│   ├── load.py
│   ├── run_pipeline.py
│   └── ml/
│       ├── build_features.py
│       ├── train_model.py
│       ├── evaluate_model.py
│       ├── predict_orders.py
│       ├── run_ml_pipeline.py
│       ├── analyze_model_errors.py
│       └── run_ml_error_adjustment.py
│
├── sql/
│   ├── 01_create_staging_tables.sql
│   ├── 02_create_analytics_tables.sql
│   ├── 03_create_views.sql
│   ├── 04_quality_checks.sql
│   └── 05_ml_tables.sql
│
├── reports/
│   ├── data_profile.csv
│   ├── data_quality_report.csv
│   ├── model_metrics.json
│   ├── confusion_matrix.csv
│   ├── feature_importance.csv
│   ├── ml_risk_band_error_analysis.csv
│   ├── ml_threshold_error_analysis.csv
│   └── ml_topk_lift_analysis.csv
│
├── docs/
│   ├── architecture.md
│   ├── business_rules.md
│   ├── ml_delivery_risk_phase.md
│   ├── ml_error_adjustment_phase.md
│   └── dashboard_phase.md
│
├── data/
│   └── raw/
│       └── README.md
│
├── tests/
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

---

## Instalación local

### 1. Clonar el repositorio

```bash
git clone https://github.com/antoniot73/retailops-bi-ml.git
cd retailops-bi-ml
```

### 2. Crear entorno virtual

```bash
python -m venv .venv
```

Activar en Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Activar en macOS/Linux:

```bash
source .venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Configurar variables de entorno

Copiar el archivo de ejemplo:

```bash
cp .env.example .env
```

En Windows PowerShell:

```powershell
copy .env.example .env
```

Editar `.env`:

```text
DATABASE_URL=postgresql://usuario:password@host/database?sslmode=require
```

> No subas `.env` a GitHub. La conexión real a Neon debe manejarse como secreto.

### 5. Agregar dataset

Colocar el archivo descargado desde Kaggle en:

```text
data/raw/archive.zip
```

El archivo `archive.zip` no se sube al repositorio.

---

## Ejecución

### Perfilado inicial del dataset

```bash
python src/run_data_assessment.py
```

Genera:

```text
reports/data_profile.csv
reports/data_profile.md
reports/data_quality_report.csv
reports/data_quality_report.md
logs/data_assessment.log
```

### Pipeline ETL completo

```bash
python src/run_pipeline.py
```

### Verificación de vistas

```bash
python src/check_views.py
```

### Pipeline ML completo

```bash
python src/ml/run_ml_pipeline.py
```

### Diagnóstico de errores ML

```bash
python src/ml/run_ml_error_adjustment.py
```

### Dashboard local

```bash
streamlit run app/streamlit_app.py
```

---

## Despliegue en Streamlit Cloud

Configuración sugerida:

| Campo | Valor |
|---|---|
| Repository | `antoniot73/retailops-bi-ml` |
| Branch | `main` |
| Main file path | `app/streamlit_app.py` |
| Python version | `3.11` |

En **Secrets** agregar:

```toml
DATABASE_URL = "postgresql://usuario:password@host/database?sslmode=require"
```

La app consultará directamente las vistas SQL creadas en PostgreSQL/Neon.

---

## Seguridad

Este repositorio no debe incluir:

```text
.env
data/raw/archive.zip
data/raw/*.csv
logs/
.venv/
models/*.joblib
.streamlit/secrets.toml
```

El archivo `.gitignore` debe proteger credenciales, datos crudos, logs, entorno virtual y modelos locales pesados.

---

## Decisiones de diseño

- El dashboard no lee CSV directamente.
- PostgreSQL/Neon funciona como capa analítica central.
- Las métricas del dashboard salen de vistas SQL.
- El módulo ML usa una vista especializada para construir el dataset de entrenamiento.
- Las advertencias de calidad de datos se conservan para trazabilidad y no se eliminan silenciosamente.
- El modelo ML se interpreta como ranking operativo, no como predicción determinista.

---

## Limitaciones

- El dataset es histórico y corresponde a Brasil entre 2016 y 2018.
- El modelo ML inicial usa regresión logística balanceada; no está calibrado como probabilidad exacta.
- La tabla de geolocalización completa no se incluye en el MVP para mantener el proyecto ligero.
- Las reseñas y análisis NLP quedan como posible fase posterior.
- El score de riesgo debe interpretarse como priorización operativa, no como certeza de retraso.

---

## Próximas mejoras

- Incorporar geolocalización agregada por estado o prefijo postal.
- Agregar análisis de reseñas y satisfacción del cliente.
- Comparar modelos ML alternativos: Random Forest, Gradient Boosting o HistGradientBoosting.
- Calibrar probabilidades del modelo.
- Crear una API con FastAPI para exponer KPIs.
- Agregar pruebas automatizadas en GitHub Actions.
- Añadir Docker para reproducibilidad.
- Integrar una versión Power BI conectada a PostgreSQL.

---

## Valor profesional del proyecto

Este proyecto demuestra competencias relevantes para roles de análisis de datos, BI, ciencia de datos e inteligencia artificial aplicada:

- Python estructurado.
- ETL reproducible.
- SQL y modelado relacional.
- PostgreSQL en nube.
- Validación de calidad de datos.
- Visualización ejecutiva en Streamlit.
- Machine Learning supervisado.
- Interpretación de métricas en problemas desbalanceados.
- Documentación técnica.
- Comunicación de insights para toma de decisiones.

---

## Licencia y uso

Proyecto desarrollado con fines educativos, de portafolio técnico y demostración profesional.

El dataset pertenece a su fuente original en Kaggle/Olist y debe usarse respetando los términos de uso de Kaggle y del proveedor del dataset.
