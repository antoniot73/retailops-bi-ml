"""
Página Streamlit: Resumen Ejecutivo.

Muestra KPIs comerciales, ventas mensuales, ranking por estado, ranking por
categoría y mezcla de métodos de pago.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Final

import pandas as pd
import streamlit as st

APP_DIR: Final[Path] = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.append(str(APP_DIR))

from utils.charts import create_bar_chart, create_line_chart  # noqa: E402
from utils.db import read_sql  # noqa: E402
from utils.formatting import format_currency, format_integer, format_percent  # noqa: E402


def configure_logger() -> logging.Logger:
    """
    Configura logger de la página.

    Returns:
        Logger configurado.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    return logging.getLogger("retailops.pages.resumen")


def load_data() -> dict[str, pd.DataFrame]:
    """
    Carga las vistas SQL necesarias para el resumen ejecutivo.

    Returns:
        Diccionario con DataFrames.
    """
    queries: dict[str, str] = {
        "summary": "SELECT * FROM vw_sales_summary;",
        "monthly": """
            SELECT purchase_month, order_count, item_count, total_revenue,
                   total_freight, avg_order_value, late_orders
            FROM vw_sales_by_month
            ORDER BY purchase_month;
        """,
        "states": """
            SELECT customer_state, order_count, total_revenue, total_freight,
                   avg_order_value
            FROM vw_sales_by_state
            ORDER BY total_revenue DESC
            LIMIT 15;
        """,
        "categories": """
            SELECT product_category_standard, order_count, item_count,
                   total_revenue, total_freight, avg_order_value
            FROM vw_sales_by_category
            ORDER BY total_revenue DESC
            LIMIT 15;
        """,
        "payments": """
            SELECT payment_type, order_count, payment_total, avg_payment_total,
                   avg_max_installments
            FROM vw_payment_mix
            ORDER BY order_count DESC;
        """,
    }

    data: dict[str, pd.DataFrame] = {}

    for name, query in queries.items():
        data[name] = read_sql(query)

    return data


def render_kpis(summary_df: pd.DataFrame) -> None:
    """
    Renderiza tarjetas KPI principales.

    Args:
        summary_df: DataFrame con vista vw_sales_summary.

    Returns:
        None.
    """
    if summary_df.empty:
        st.warning("No hay datos en vw_sales_summary.")
        return

    row = summary_df.iloc[0]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Ingreso total", format_currency(row.get("total_revenue")))
    col2.metric("Órdenes con items", format_integer(row.get("orders_with_items")))
    col3.metric("Ticket promedio", format_currency(row.get("avg_order_value")))
    col4.metric("Tasa entrega tardía", format_percent(row.get("late_delivery_rate")))

    col5, col6, col7, col8 = st.columns(4)
    col5.metric("Flete total", format_currency(row.get("total_freight")))
    col6.metric("Flete promedio item", format_currency(row.get("avg_item_freight")))
    col7.metric("Días entrega promedio", f"{float(row.get('avg_delivery_days') or 0):.2f}")
    col8.metric("Días entrega mediana", f"{float(row.get('median_delivery_days') or 0):.2f}")


def render_charts(data: dict[str, pd.DataFrame]) -> None:
    """
    Renderiza gráficas ejecutivas.

    Args:
        data: Diccionario con DataFrames.

    Returns:
        None.
    """
    monthly_df = data["monthly"]
    states_df = data["states"]
    categories_df = data["categories"]
    payments_df = data["payments"]

    st.markdown("### Tendencia mensual")
    fig_monthly = create_line_chart(
        monthly_df,
        x="purchase_month",
        y="total_revenue",
        title="Ingresos mensuales",
        labels={"purchase_month": "Mes", "total_revenue": "Ingreso"},
    )
    st.plotly_chart(fig_monthly, use_container_width=True)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### Top estados por ingreso")
        fig_states = create_bar_chart(
            states_df.sort_values("total_revenue", ascending=True),
            x="customer_state",
            y="total_revenue",
            title="Estados con mayor ingreso",
            orientation="h",
            labels={"customer_state": "Estado", "total_revenue": "Ingreso"},
        )
        st.plotly_chart(fig_states, use_container_width=True)

    with col2:
        st.markdown("### Top categorías por ingreso")
        fig_categories = create_bar_chart(
            categories_df.sort_values("total_revenue", ascending=True),
            x="product_category_standard",
            y="total_revenue",
            title="Categorías con mayor ingreso",
            orientation="h",
            labels={"product_category_standard": "Categoría", "total_revenue": "Ingreso"},
        )
        st.plotly_chart(fig_categories, use_container_width=True)

    st.markdown("### Métodos de pago")
    fig_payments = create_bar_chart(
        payments_df,
        x="payment_type",
        y="order_count",
        title="Órdenes por método de pago principal",
        labels={"payment_type": "Método de pago", "order_count": "Órdenes"},
    )
    st.plotly_chart(fig_payments, use_container_width=True)


def render_tables(data: dict[str, pd.DataFrame]) -> None:
    """
    Renderiza tablas de soporte.

    Args:
        data: Diccionario con DataFrames.

    Returns:
        None.
    """
    with st.expander("Ver datos agregados por estado"):
        st.dataframe(data["states"], use_container_width=True)

    with st.expander("Ver datos agregados por categoría"):
        st.dataframe(data["categories"], use_container_width=True)

    with st.expander("Ver mezcla de pagos"):
        st.dataframe(data["payments"], use_container_width=True)


def main() -> None:
    """
    Orquesta la página de resumen ejecutivo.
    """
    logger = configure_logger()
    st.title("📊 Resumen Ejecutivo")
    st.caption("KPIs comerciales, ventas mensuales, estados, categorías y pagos.")

    try:
        logger.info("Cargando datos del resumen ejecutivo.")
        data = load_data()
        render_kpis(data["summary"])
        render_charts(data)
        render_tables(data)
    except Exception as exc:
        logger.exception("Error en resumen ejecutivo: %s", exc)
        st.error("No se pudo cargar el Resumen Ejecutivo.")
        st.exception(exc)


if __name__ == "__main__":
    main()
