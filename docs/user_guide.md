# User Guide — RetailOps BI ML

**App:** <https://retailops-bi-ml.streamlit.app/>  
**Repositorio:** <https://github.com/antoniot73/retailops-bi-ml>  
**Autor:** Antonio Nicolás Toro González  
**Programa:** Maestría en Inteligencia Artificial para la Transformación Digital  
**Versión de guía:** 1.0  
**Última actualización:** 2026-06-07  

---

## 1. Propósito de la aplicación

**RetailOps BI ML** es una aplicación de inteligencia comercial, logística, calidad de datos y riesgo predictivo para e-commerce. Su propósito es convertir datos transaccionales de comercio electrónico en una herramienta de análisis para apoyar decisiones de negocio.

La aplicación integra un flujo end-to-end:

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

A diferencia de un dashboard que lee archivos CSV directamente, esta solución utiliza una arquitectura más cercana a un entorno profesional: los datos son procesados, validados, cargados a PostgreSQL/Neon y consultados mediante vistas SQL diseñadas para análisis BI y Machine Learning.

---

## 2. Origen del dataset

El dataset utilizado es **Brazilian E-Commerce Public Dataset by Olist**, publicado en Kaggle. Contiene información histórica de órdenes de e-commerce realizadas en Brasil entre 2016 y 2018.

Para esta versión MVP se integran principalmente datos de:

| Tabla fuente | Uso en la aplicación |
|---|---|
| `olist_orders_dataset.csv` | Pedidos, estatus y fechas de compra/entrega |
| `olist_order_items_dataset.csv` | Items vendidos, precios, flete y vendedores |
| `olist_customers_dataset.csv` | Clientes, ciudades y estados |
| `olist_products_dataset.csv` | Productos, categorías y dimensiones |
| `product_category_name_translation.csv` | Traducción de categorías |
| `olist_order_payments_dataset.csv` | Tipo de pago, cuotas y monto pagado |
| `olist_sellers_dataset.csv` | Vendedores, ciudad y estado |

**Justificación:** documentar el origen de los datos permite interpretar correctamente el alcance del análisis. El dataset corresponde a Brasil y a un periodo histórico específico, por lo que los resultados deben leerse como un caso aplicado de portafolio y no como un diagnóstico actual del mercado.

---

## 3. Público objetivo

Esta app está pensada para:

- Reclutadores y evaluadores técnicos que necesitan revisar un proyecto end-to-end.
- Analistas de datos interesados en entender KPIs comerciales y logísticos.
- Usuarios de negocio que desean explorar ventas, flete, entregas y riesgos.
- Estudiantes o profesionales que buscan una referencia práctica de integración entre Python, SQL, BI y ML.

**Justificación:** el proyecto está diseñado para comunicar valor tanto técnico como ejecutivo. Por eso combina visualización, métricas, calidad de datos y predicción en una misma interfaz.

---

## 4. Cómo navegar la aplicación

La aplicación se navega desde el **menú lateral izquierdo** de Streamlit. Desde ahí se puede acceder a las páginas principales:

1. **Portada**
2. **Resumen Ejecutivo**
3. **Logística**
4. **Estadística Descriptiva**
5. **Calidad de Datos**
6. **Predicción ML**

La barra lateral también muestra información técnica de conexión, como el host y la base de datos configurada, sin exponer credenciales.

**Justificación:** la navegación por páginas separa el análisis por propósito. Esto evita mezclar indicadores ejecutivos, análisis logístico, estadística, auditoría de calidad y Machine Learning en una sola pantalla.

---

## 5. Portada

La portada presenta una visión general del proyecto. Incluye:

- Descripción de la aplicación.
- Propósito de negocio.
- Origen del dataset.
- Arquitectura implementada.
- KPIs generales:
  - Órdenes totales.
  - Órdenes entregadas.
  - Items vendidos.
  - Tasa de entrega tardía.
- Lista de páginas disponibles.

**Cómo usarla:** inicia aquí para entender qué problema resuelve la aplicación, qué datos utiliza y qué flujo técnico implementa.

**Justificación:** la portada funciona como contexto ejecutivo. Antes de revisar gráficas o métricas detalladas, el usuario necesita conocer el propósito, la fuente de datos y la arquitectura del sistema.

---

## 6. Resumen Ejecutivo

La sección **Resumen Ejecutivo** concentra los principales indicadores comerciales. Muestra:

- KPIs de ventas y operación.
- Ventas mensuales.
- Ranking de estados por ingreso.
- Ranking de categorías por ingreso.
- Mezcla de métodos de pago.

**Preguntas que responde:**

- ¿Cuánto se vendió?
- ¿Cómo evoluciona el ingreso en el tiempo?
- ¿Qué estados concentran mayor demanda?
- ¿Qué categorías generan más ventas?
- ¿Qué métodos de pago predominan?

**Cómo usarla:** revisa primero las tarjetas KPI y después las gráficas de tendencia y rankings. Los rankings ayudan a identificar concentración comercial por geografía y categoría.

**Justificación:** esta sección permite tener una lectura rápida del desempeño general del negocio. Es la vista principal para usuarios ejecutivos porque resume volumen, ingresos, categorías, estados y pagos en un solo módulo.

---

## 7. Logística

La sección **Logística** analiza costos de flete, tiempos de entrega y retrasos. Incluye indicadores y visualizaciones asociados a:

- Flete total y promedio.
- Días promedio de entrega.
- Tasa de entrega tardía.
- Desempeño logístico por estado.
- Relación entre costos logísticos y operación comercial.

**Preguntas que responde:**

- ¿Dónde se concentran los retrasos?
- ¿Qué estados presentan mayor riesgo operativo?
- ¿Cómo se comporta el flete por ubicación?
- ¿Qué tan eficiente es la promesa de entrega?

**Cómo usarla:** identifica estados con altos costos de flete o alta tasa de retraso. Esta sección debe leerse junto con el Resumen Ejecutivo para distinguir regiones de alto valor comercial frente a regiones de alta complejidad logística.

**Justificación:** en e-commerce, vender más no siempre significa operar mejor. La logística impacta la experiencia del cliente, los costos y la rentabilidad; por eso esta sección separa el análisis operativo del análisis puramente comercial.

---

## 8. Estadística Descriptiva

La sección **Estadística Descriptiva** muestra la distribución de variables clave y posibles anomalías. Incluye:

- Histogramas.
- Boxplots.
- Diagramas de dispersión.
- Detección de outliers.
- Exploración de precios, fletes y tiempos.

**Preguntas que responde:**

- ¿Cómo se distribuyen los precios?
- ¿Cómo se distribuyen los fletes?
- ¿Existen valores atípicos?
- ¿Hay relación entre precio y flete?
- ¿Qué patrones no son visibles en tablas agregadas?

**Cómo usarla:** usa los histogramas para entender concentraciones y asimetrías; usa los boxplots para detectar dispersión y valores extremos; usa las gráficas de dispersión para observar relaciones entre variables.

**Justificación:** la estadística descriptiva ayuda a entender la estructura de los datos antes de tomar decisiones. Esta sección complementa los KPIs agregados mostrando variabilidad, concentración y anomalías.

---

## 9. Calidad de Datos

La sección **Calidad de Datos** presenta validaciones de integridad y advertencias del pipeline. Muestra controles como:

- Duplicados en llaves principales.
- Valores negativos en precios, fletes o pagos.
- Órdenes sin items.
- Órdenes sin pago.
- Productos sin categoría.
- Fechas incoherentes.
- Controles en estado `PASS`, `REVIEW` o `FAIL`.

**Cómo interpretar los estados:**

| Estado | Interpretación |
|---|---|
| `PASS` | La validación pasó correctamente. |
| `REVIEW` | Existe una advertencia que debe monitorearse, pero no bloquea el análisis. |
| `FAIL` | Existe un problema crítico que debe resolverse antes de confiar en el indicador. |

**Cómo usarla:** revisa primero las tarjetas de conteo por estado. Después consulta la tabla de controles en `REVIEW` o `FAIL`. Los controles críticos deben permanecer en `PASS` para considerar confiables los indicadores principales.

**Justificación:** ningún dashboard es confiable si no documenta la calidad de sus datos. Esta sección aporta trazabilidad, transparencia y control sobre la integridad de la información usada en BI y ML.

---

## 10. Predicción ML — Delivery Risk

La sección **Predicción ML** integra el modelo de riesgo de entrega tardía. Su objetivo es estimar qué pedidos tienen mayor riesgo operativo de entregarse después de la fecha estimada.

La sección incluye:

- Resumen de la base modelable.
- Métricas del modelo.
- Scores de riesgo.
- Riesgo promedio por estado.
- Riesgo promedio por categoría.
- Pedidos de alto riesgo.
- Diagnóstico por banda de riesgo.
- Recomendaciones de umbral.
- Análisis Top-K operativo.

### 10.1 Variable objetivo

```text
late_delivery = 1 si order_delivered_customer_date > order_estimated_delivery_date
late_delivery = 0 en caso contrario
```

### 10.2 Modelo utilizado

El modelo inicial usa:

```text
LogisticRegression(class_weight="balanced")
```

Se eligió como modelo base porque es interpretable, rápido y adecuado para una primera versión de clasificación binaria con datos desbalanceados.

### 10.3 Cómo interpretar el modelo

El modelo no debe interpretarse como una predicción perfecta por pedido. Debe interpretarse como un **ranking operativo de riesgo**.

La lectura recomendada es:

- Pedidos con score alto requieren mayor monitoreo.
- Estados con mayor score promedio pueden indicar complejidad logística.
- Categorías con mayor riesgo pueden requerir revisión de tiempos o proveedores.
- El Top-K permite priorizar grupos de pedidos donde se concentra más riesgo.

### 10.4 Top-K operativo

El análisis Top-K muestra qué tan útil es el modelo para priorizar los pedidos con mayor riesgo. Por ejemplo, el Top 10% de riesgo representa el grupo de pedidos donde la concentración de retrasos es mayor que la tasa base.

**Justificación:** en problemas desbalanceados, como la entrega tardía, no basta con observar accuracy. El valor del modelo está en priorizar pedidos con mayor riesgo para enfocar recursos operativos.

---

## 11. Recomendaciones de lectura del dashboard

Para una revisión completa, se sugiere este orden:

1. **Portada:** entender propósito, dataset y arquitectura.
2. **Resumen Ejecutivo:** revisar desempeño comercial.
3. **Logística:** detectar problemas de flete y retrasos.
4. **Estadística Descriptiva:** observar distribuciones y anomalías.
5. **Calidad de Datos:** validar confiabilidad de la información.
6. **Predicción ML:** analizar riesgo y priorización operativa.

**Justificación:** este orden va de lo general a lo específico. Primero se entiende el negocio, después la operación, luego la estructura estadística, posteriormente la calidad y finalmente la predicción.

---

## 12. Indicadores clave

| Indicador | Descripción | Uso recomendado |
|---|---|---|
| Órdenes totales | Total de pedidos registrados | Tamaño general de operación |
| Órdenes entregadas | Pedidos entregados con fecha válida | Base de análisis logístico |
| Items vendidos | Productos vendidos en las órdenes | Volumen comercial |
| Ingreso total | Suma de precios de items | Medición de ventas |
| Flete total | Suma del flete asociado a items | Medición de costo logístico |
| Ticket promedio | Ingreso dividido entre órdenes | Valor promedio por orden |
| Tasa tardía | Pedidos entregados tarde / pedidos entregados | Desempeño logístico |
| Score de riesgo | Salida del modelo ML | Priorización operativa |

**Justificación:** definir los indicadores evita interpretaciones ambiguas y mejora la comunicación entre usuarios técnicos y no técnicos.

---

## 13. Limitaciones de interpretación

La aplicación tiene las siguientes limitaciones:

- El dataset es histórico y corresponde a Brasil entre 2016 y 2018.
- Los resultados no deben interpretarse como comportamiento actual del mercado.
- La tabla completa de geolocalización no forma parte del MVP.
- El modelo ML inicial no está calibrado como probabilidad exacta.
- El score de riesgo debe leerse como priorización operativa, no como certeza de retraso.
- Las advertencias de calidad no se eliminan automáticamente; se reportan para trazabilidad.

**Justificación:** declarar limitaciones protege la interpretación del análisis y evita conclusiones fuera del alcance de los datos.

---

## 14. Solución de problemas comunes

| Problema | Posible causa | Acción sugerida |
|---|---|---|
| La app no carga datos | `DATABASE_URL` no configurada | Revisar Streamlit Secrets o `.env` local |
| Error de autenticación | Contraseña de Neon incorrecta | Regenerar o actualizar credencial |
| Error de tabla inexistente | Pipeline no ejecutado o base equivocada | Ejecutar `python src/run_pipeline.py` |
| Página ML sin métricas | Modelo no entrenado | Ejecutar `python src/ml/run_ml_pipeline.py` |
| Página ML sin diagnóstico | Ajuste de errores no ejecutado | Ejecutar `python src/ml/run_ml_error_adjustment.py` |
| Gráficas vacías | Vista SQL sin registros | Verificar carga y vistas en PostgreSQL |

**Justificación:** esta sección reduce fricción para usuarios técnicos que quieran reproducir o mantener el proyecto.

---

## 15. Buenas prácticas de uso

- Revisar primero la calidad de datos antes de interpretar resultados sensibles.
- No comparar regiones solo por ventas; considerar también flete y retrasos.
- Leer el modelo ML como herramienta de priorización, no como sentencia definitiva.
- Documentar cualquier cambio de dataset, pipeline o conexión.
- No subir credenciales, `.env`, datos crudos ni modelos pesados al repositorio.

**Justificación:** estas prácticas mantienen la confiabilidad, seguridad y reproducibilidad del proyecto.

---

## 16. Resumen ejecutivo final

**RetailOps BI ML** integra datos, ingeniería, BI y Machine Learning en una aplicación web orientada a análisis de e-commerce. La app permite entender desempeño comercial, operación logística, calidad de datos y riesgo de entrega tardía en una sola interfaz.

La principal aportación del proyecto es demostrar un flujo completo:

```text
datos crudos → procesamiento estructurado → base SQL → dashboard BI → modelo predictivo → interpretación ejecutiva
```

Este flujo muestra cómo una organización puede transformar datos dispersos en una herramienta para monitoreo, análisis y priorización operativa.

---

## 17. Referencias y enlaces

- App publicada: <https://retailops-bi-ml.streamlit.app/>
- Repositorio GitHub: <https://github.com/antoniot73/retailops-bi-ml>
- Dataset: <https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce>

