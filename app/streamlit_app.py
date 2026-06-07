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
    st.subheader("Inteligencia comercial, logística, calidad de datos y base predictiva para e-commerce")
    st.write(
        "Proyecto end-to-end conectado a PostgreSQL/Neon. "
        "El pipeline ETL ya carga datos Olist, crea tablas analíticas, vistas BI "
        "y una vista base para Machine Learning."
    )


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


def render_project_flow() -> None:
    """
    Renderiza el flujo arquitectónico del proyecto.

    Returns:
        None.
    """
    st.markdown("### Flujo implementado")
    st.code(
        """archive.zip / Olist CSV
   ↓
Python ETL estructurado
   ↓
PostgreSQL / Neon
   ↓
Tablas staging + analytics
   ↓
Vistas BI + vista ML
   ↓
Streamlit Dashboard""",
        language="text",
    )


def render_next_steps() -> None:
    """
    Renderiza navegación sugerida.

    Returns:
        None.
    """
    st.markdown("### Páginas disponibles")
    st.write(
        "Usa el menú lateral de Streamlit para navegar por el resumen ejecutivo, "
        "logística, estadística descriptiva, calidad de datos y ML Delivery Risk."
    )

    checks: list[str] = [
        "Resumen Ejecutivo: KPIs, ventas mensuales, estados, categorías y pagos.",
        "Logística: flete, tiempos de entrega y retrasos por estado.",
        "Estadística: histogramas, dispersión, boxplots y outliers.",
        "Calidad de Datos: validaciones críticas y advertencias del pipeline.",
        "Predicción ML: vista base para entrenar el modelo de riesgo de entrega tardía.",
    ]

    for item in checks:
        st.write(f"✅ {item}")


def main() -> None:
    """
    Orquesta la portada principal del dashboard.

    Secuencia:
    1. Configura página y logging.
    2. Renderiza encabezado y barra lateral.
    3. Verifica conexión consultando vw_sales_summary.
    4. Muestra estado del proyecto y flujo implementado.
    """
    configure_page()
    logger = configure_logging()
    render_sidebar()
    render_header()

    try:
        logger.info("Consultando estado general del proyecto.")
        status_df = load_project_status()
        render_status_cards(status_df)
        render_project_flow()
        render_next_steps()
    except Exception as exc:
        logger.exception("No se pudo renderizar la portada: %s", exc)
        st.error("No se pudo conectar al backend analítico.")
        st.exception(exc)
        st.info("Verifica que `.env` tenga DATABASE_URL y que el pipeline se haya ejecutado.")


if __name__ == "__main__":
    main()
