"""
Página Streamlit: Logística.

Analiza flete, tiempos de entrega y entregas tardías por estado.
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

from utils.charts import create_bar_chart, create_scatterplot  # noqa: E402
from utils.db import read_sql  # noqa: E402
from utils.formatting import format_currency, format_decimal, format_integer, format_percent  # noqa: E402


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
    return logging.getLogger("retailops.pages.logistica")


def load_data() -> dict[str, pd.DataFrame]:
    """
    Carga vistas logísticas desde PostgreSQL.

    Returns:
        Diccionario de DataFrames.
    """
    queries: dict[str, str] = {
        "delivery": """
            SELECT customer_state, total_orders, delivered_orders, late_orders,
                   late_delivery_rate, avg_delivery_days, median_delivery_days,
                   avg_estimated_delivery_days, avg_delay_days_when_late
            FROM vw_delivery_performance
            ORDER BY late_delivery_rate DESC NULLS LAST;
        """,
        "freight": """
            SELECT customer_state, order_count, total_revenue, total_freight,
                   avg_item_freight, freight_to_price_ratio
            FROM vw_freight_by_state
            ORDER BY total_freight DESC NULLS LAST;
        """,
        "scatter": """
            SELECT f.customer_state,
                   f.avg_item_freight,
                   f.freight_to_price_ratio,
                   d.late_delivery_rate,
                   d.avg_delivery_days
            FROM vw_freight_by_state f
            INNER JOIN vw_delivery_performance d
                ON f.customer_state = d.customer_state
            WHERE f.avg_item_freight IS NOT NULL
              AND d.late_delivery_rate IS NOT NULL
            ORDER BY d.late_delivery_rate DESC;
        """,
    }

    data: dict[str, pd.DataFrame] = {}

    for name, query in queries.items():
        data[name] = read_sql(query)

    return data


def render_kpis(delivery_df: pd.DataFrame, freight_df: pd.DataFrame) -> None:
    """
    Renderiza KPIs logísticos globales agregados.

    Args:
        delivery_df: Vista de desempeño de entregas.
        freight_df: Vista de flete por estado.

    Returns:
        None.
    """
    if delivery_df.empty or freight_df.empty:
        st.warning("No hay datos suficientes para KPIs logísticos.")
        return

    delivered_total = delivery_df["delivered_orders"].sum()
    late_total = delivery_df["late_orders"].sum()
    late_rate = late_total / delivered_total if delivered_total else 0

    total_freight = freight_df["total_freight"].sum()
    avg_delivery_days = delivery_df["avg_delivery_days"].mean()
    avg_freight = freight_df["avg_item_freight"].mean()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Entregadas", format_integer(delivered_total))
    col2.metric("Entregas tardías", format_integer(late_total))
    col3.metric("Tasa tardía", format_percent(late_rate))
    col4.metric("Flete total", format_currency(total_freight))

    col5, col6 = st.columns(2)
    col5.metric("Días promedio entrega", format_decimal(avg_delivery_days))
    col6.metric("Flete promedio item", format_currency(avg_freight))


def render_charts(data: dict[str, pd.DataFrame]) -> None:
    """
    Renderiza gráficas logísticas.

    Args:
        data: Diccionario con DataFrames.

    Returns:
        None.
    """
    delivery_df = data["delivery"]
    freight_df = data["freight"]
    scatter_df = data["scatter"]

    col1, col2 = st.columns(2)

    with col1:
        fig_late = create_bar_chart(
            delivery_df.sort_values("late_delivery_rate", ascending=True),
            x="customer_state",
            y="late_delivery_rate",
            title="Tasa de entrega tardía por estado",
            orientation="h",
            labels={"customer_state": "Estado", "late_delivery_rate": "Tasa tardía"},
        )
        st.plotly_chart(fig_late, use_container_width=True)

    with col2:
        fig_days = create_bar_chart(
            delivery_df.sort_values("avg_delivery_days", ascending=True),
            x="customer_state",
            y="avg_delivery_days",
            title="Días promedio de entrega por estado",
            orientation="h",
            labels={"customer_state": "Estado", "avg_delivery_days": "Días"},
        )
        st.plotly_chart(fig_days, use_container_width=True)

    col3, col4 = st.columns(2)

    with col3:
        fig_freight = create_bar_chart(
            freight_df.sort_values("avg_item_freight", ascending=True),
            x="customer_state",
            y="avg_item_freight",
            title="Flete promedio por estado",
            orientation="h",
            labels={"customer_state": "Estado", "avg_item_freight": "Flete promedio"},
        )
        st.plotly_chart(fig_freight, use_container_width=True)

    with col4:
        fig_scatter = create_scatterplot(
            scatter_df,
            x="avg_item_freight",
            y="late_delivery_rate",
            title="Flete promedio vs. tasa de retraso",
            labels={
                "avg_item_freight": "Flete promedio",
                "late_delivery_rate": "Tasa tardía",
            },
            hover_data=["customer_state", "avg_delivery_days"],
        )
        st.plotly_chart(fig_scatter, use_container_width=True)


def render_tables(data: dict[str, pd.DataFrame]) -> None:
    """
    Renderiza tablas de detalle logístico.

    Args:
        data: Diccionario con DataFrames.

    Returns:
        None.
    """
    st.markdown("### Estados con mayor riesgo operativo")
    risk_df = data["scatter"].copy()

    if not risk_df.empty:
        risk_df["combined_rank_score"] = (
            risk_df["late_delivery_rate"].rank(ascending=False)
            + risk_df["avg_item_freight"].rank(ascending=False)
        )
        risk_df = risk_df.sort_values("combined_rank_score").head(10)

    st.dataframe(risk_df, use_container_width=True)

    with st.expander("Ver desempeño de entrega por estado"):
        st.dataframe(data["delivery"], use_container_width=True)

    with st.expander("Ver flete por estado"):
        st.dataframe(data["freight"], use_container_width=True)


def main() -> None:
    """
    Orquesta la página de logística.
    """
    logger = configure_logger()
    st.title("🚚 Logística")
    st.caption("Análisis de flete, tiempos de entrega y entregas tardías por estado.")

    try:
        logger.info("Cargando datos de logística.")
        data = load_data()
        render_kpis(data["delivery"], data["freight"])
        render_charts(data)
        render_tables(data)
    except Exception as exc:
        logger.exception("Error en página logística: %s", exc)
        st.error("No se pudo cargar la página de Logística.")
        st.exception(exc)


if __name__ == "__main__":
    main()
