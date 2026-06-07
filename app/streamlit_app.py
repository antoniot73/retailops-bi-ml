"""
Aplicación principal de Streamlit para RetailOps BI.

Esta página actúa como portada ejecutiva del proyecto y verifica la conexión
a PostgreSQL/Neon. Las páginas analíticas se encuentran en app/pages/.

Ejecución local:
    streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Final

import pandas as pd
import streamlit as st

APP_DIR: Final[Path] = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.append(str(APP_DIR))

from utils.db import get_database_url_summary, read_sql  # noqa: E402
from utils.formatting import format_integer, format_percent  # noqa: E402


def configure_logging() -> logging.Logger:
    """
    Configura logging para la aplicación Streamlit.

    Returns:
        Logger configurado para registrar eventos de la app.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    return logging.getLogger("retailops.streamlit")


def configure_page() -> None:
    """
    Configura metadatos y layout de Streamlit.

    Returns:
        None.
    """
    st.set_page_config(
        page_title="RetailOps BI",
        page_icon="📦",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def load_project_status() -> pd.DataFrame:
    """
    Consulta una vista mínima para verificar que PostgreSQL responde.

    Returns:
        DataFrame con resumen general de ventas.

    Raises:
        RuntimeError: Si la consulta falla desde la capa de conexión.
    """
    query = "SELECT * FROM vw_sales_summary;"
    return read_sql(query)


def render_sidebar() -> None:
    """
    Renderiza información lateral de estado técnico.

    Returns:
        None.
    """
    st.sidebar.title("RetailOps BI")
    st.sidebar.caption("E-commerce analytics con Olist, PostgreSQL/Neon y Streamlit.")

    try:
        summary = get_database_url_summary()

        if summary.get("has_database_url"):
            st.sidebar.success("Conexión configurada")
            st.sidebar.write(f"**Host:** `{summary.get('host', 'no disponible')}`")
            st.sidebar.write(f"**Base:** `{summary.get('database', 'no disponible')}`")
        else:
            st.sidebar.error("DATABASE_URL no configurada")
    except Exception as exc:
        st.sidebar.error("No se pudo leer configuración")
        st.sidebar.caption(str(exc))


def render_header() -> None:
    """
    Renderiza encabezado ejecutivo de la portada.

    Returns:
        None.
    """
    st.title("📦 RetailOps BI")
    st.subheader(
        "Inteligencia comercial, logística, calidad de datos y riesgo predictivo para e-commerce"
    )


def render_project_description() -> None:
    """
    Renderiza una introducción ejecutiva sin duplicar información.

    La sección cubre:
    1. Qué es la aplicación.
    2. Qué problema de negocio atiende.
    3. Qué dataset utiliza.
    4. Qué arquitectura implementa.
    """
    logger = logging.getLogger("retailops.streamlit")

    try:
        st.markdown("### Descripción y propósito")

        st.markdown(
            """
            **RetailOps BI** es una solución end-to-end de analítica de datos para
            e-commerce. Integra un pipeline ETL en Python, una base PostgreSQL en
            Neon, vistas SQL de negocio, un dashboard interactivo en Streamlit y una
            sección de Machine Learning para estimar riesgo de entrega tardía.

            El propósito de la aplicación es transformar datos operativos en una
            herramienta de toma de decisiones. Permite analizar ventas, órdenes,
            ticket promedio, costos de flete, desempeño logístico, calidad de datos y
            riesgo predictivo por pedido, estado y categoría.
            """
        )

        st.markdown("### Origen del dataset")

        st.markdown(
            """
            El dataset utilizado es **Brazilian E-Commerce Public Dataset by Olist**,
            publicado en Kaggle. Contiene aproximadamente 100 mil órdenes de
            e-commerce realizadas entre 2016 y 2018 en Brasil, con información de
            pedidos, productos, clientes, pagos, flete, vendedores, ubicación y reseñas.

            Para esta versión MVP se integran órdenes, productos vendidos, clientes,
            pagos, vendedores y categorías de producto. La interfaz no consulta CSVs:
            los datos son procesados, validados y cargados previamente en
            PostgreSQL/Neon.
            """
        )

        with st.expander("Arquitectura implementada", expanded=False):
            st.code(
                """Olist CSV
   ↓
Python ETL estructurado
   ↓
PostgreSQL / Neon
   ↓
Tablas staging + analytics
   ↓
Vistas SQL BI + ML
   ↓
Streamlit Dashboard""",
                language="text",
            )

        st.divider()

    except Exception as exc:
        logger.exception("Error al renderizar la descripción del proyecto: %s", exc)
        st.warning("No fue posible cargar la descripción inicial del proyecto.")


def render_status_cards(status_df: pd.DataFrame) -> None:
    """
    Renderiza tarjetas de estado del proyecto a partir de vw_sales_summary.

    Args:
        status_df: DataFrame con una fila de resumen.

    Returns:
        None.
    """
    if status_df.empty:
        st.warning("La vista vw_sales_summary no devolvió datos.")
        return

    row = status_df.iloc[0]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Órdenes totales", format_integer(row.get("total_orders", 0)))
    col2.metric("Órdenes entregadas", format_integer(row.get("delivered_orders", 0)))
    col3.metric("Items vendidos", format_integer(row.get("total_items", 0)))
    col4.metric("Tasa tardía", format_percent(row.get("late_delivery_rate", 0.0)))


def render_available_pages() -> None:
    """
    Renderiza una guía breve de navegación.

    Returns:
        None.
    """
    st.markdown("### Páginas disponibles")
    st.write(
        "Usa el menú lateral de Streamlit para navegar por los módulos analíticos."
    )

    checks: list[str] = [
        "Resumen Ejecutivo: KPIs, ventas mensuales, estados, categorías y pagos.",
        "Logística: flete, tiempos de entrega y retrasos por estado.",
        "Estadística: histogramas, dispersión, boxplots y outliers.",
        "Calidad de Datos: validaciones críticas y advertencias del pipeline.",
        (
            "Predicción ML: métricas del modelo, scores de riesgo, diagnóstico de "
            "errores y priorización Top-K."
        ),
    ]

    for item in checks:
        st.write(f"✅ {item}")


def main() -> None:
    """
    Orquesta la portada principal del dashboard.

    Secuencia:
    1. Configura página y logging.
    2. Renderiza encabezado, barra lateral y descripción del proyecto.
    3. Verifica conexión consultando vw_sales_summary.
    4. Muestra KPIs principales y navegación disponible.
    """
    configure_page()
    logger = configure_logging()
    render_sidebar()
    render_header()
    render_project_description()

    try:
        logger.info("Consultando estado general del proyecto.")
        status_df = load_project_status()
        render_status_cards(status_df)
        render_available_pages()
    except Exception as exc:
        logger.exception("No se pudo renderizar la portada: %s", exc)
        st.error("No se pudo conectar al backend analítico.")
        st.exception(exc)
        st.info("Verifica que `.env` tenga DATABASE_URL y que el pipeline se haya ejecutado.")


if __name__ == "__main__":
    main()
