"""
Página Streamlit: Estadística descriptiva.

Incluye histogramas, boxplots, dispersión y tabla de outliers IQR.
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

from utils.charts import create_boxplot, create_histogram, create_scatterplot  # noqa: E402
from utils.db import read_sql  # noqa: E402
from utils.formatting import format_integer, format_percent  # noqa: E402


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
    return logging.getLogger("retailops.pages.estadistica")


def load_data() -> dict[str, pd.DataFrame]:
    """
    Carga muestras y vistas estadísticas.

    Returns:
        Diccionario con DataFrames.
    """
    queries: dict[str, str] = {
        "items_sample": """
            SELECT order_id, order_item_id, price, freight_value, freight_ratio
            FROM fact_order_items
            WHERE price IS NOT NULL
              AND freight_value IS NOT NULL
            LIMIT 50000;
        """,
        "state_sample": """
            SELECT c.customer_state, i.price, i.freight_value
            FROM fact_order_items i
            INNER JOIN fact_orders o
                ON i.order_id = o.order_id
            INNER JOIN dim_customers c
                ON o.customer_id = c.customer_id
            WHERE i.price IS NOT NULL
              AND i.freight_value IS NOT NULL
            LIMIT 50000;
        """,
        "outliers": """
            SELECT order_id, order_item_id, product_id, seller_id,
                   price, freight_value, is_price_outlier, is_freight_outlier
            FROM vw_outliers_price_freight
            WHERE is_price_outlier = TRUE
               OR is_freight_outlier = TRUE
            ORDER BY price DESC NULLS LAST, freight_value DESC NULLS LAST
            LIMIT 2000;
        """,
    }

    data: dict[str, pd.DataFrame] = {}

    for name, query in queries.items():
        data[name] = read_sql(query)

    return data


def render_kpis(items_df: pd.DataFrame, outliers_df: pd.DataFrame) -> None:
    """
    Renderiza KPIs estadísticos básicos.

    Args:
        items_df: Muestra de items.
        outliers_df: Tabla de outliers.

    Returns:
        None.
    """
    if items_df.empty:
        st.warning("No hay datos de items para estadística descriptiva.")
        return

    total_sample = len(items_df)
    outlier_rows = len(outliers_df)
    price_mean = items_df["price"].mean()
    freight_mean = items_df["freight_value"].mean()

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Items en muestra", format_integer(total_sample))
    col2.metric("Outliers listados", format_integer(outlier_rows))
    col3.metric("Precio promedio", f"{price_mean:,.2f}")
    col4.metric("Flete promedio", f"{freight_mean:,.2f}")


def render_charts(data: dict[str, pd.DataFrame]) -> None:
    """
    Renderiza gráficas estadísticas.

    Args:
        data: Diccionario con DataFrames.

    Returns:
        None.
    """
    items_df = data["items_sample"]
    state_df = data["state_sample"]

    col1, col2 = st.columns(2)

    with col1:
        fig_price = create_histogram(
            items_df,
            x="price",
            title="Distribución de precios",
            nbins=60,
            labels={"price": "Precio"},
        )
        st.plotly_chart(fig_price, use_container_width=True)

    with col2:
        fig_freight = create_histogram(
            items_df,
            x="freight_value",
            title="Distribución de fletes",
            nbins=60,
            labels={"freight_value": "Flete"},
        )
        st.plotly_chart(fig_freight, use_container_width=True)

    col3, col4 = st.columns(2)

    with col3:
        top_states = (
            state_df.groupby("customer_state", as_index=False)
            .size()
            .sort_values("size", ascending=False)
            .head(12)["customer_state"]
            .tolist()
        )
        filtered_state_df = state_df[state_df["customer_state"].isin(top_states)]
        fig_box = create_boxplot(
            filtered_state_df,
            x="customer_state",
            y="freight_value",
            title="Boxplot de flete por estado",
            labels={"customer_state": "Estado", "freight_value": "Flete"},
        )
        st.plotly_chart(fig_box, use_container_width=True)

    with col4:
        fig_scatter = create_scatterplot(
            items_df.head(10000),
            x="price",
            y="freight_value",
            title="Precio vs. flete",
            labels={"price": "Precio", "freight_value": "Flete"},
        )
        st.plotly_chart(fig_scatter, use_container_width=True)


def render_outliers(outliers_df: pd.DataFrame) -> None:
    """
    Renderiza tabla de outliers por regla IQR.

    Args:
        outliers_df: DataFrame con outliers.

    Returns:
        None.
    """
    st.markdown("### Outliers por regla IQR")

    if outliers_df.empty:
        st.success("No se encontraron outliers en la vista consultada.")
        return

    price_outliers = int(outliers_df["is_price_outlier"].sum())
    freight_outliers = int(outliers_df["is_freight_outlier"].sum())

    col1, col2 = st.columns(2)
    col1.metric("Outliers de precio listados", format_integer(price_outliers))
    col2.metric("Outliers de flete listados", format_integer(freight_outliers))

    st.dataframe(outliers_df, use_container_width=True)


def main() -> None:
    """
    Orquesta la página de estadística descriptiva.
    """
    logger = configure_logger()
    st.title("📈 Estadística Descriptiva")
    st.caption("Distribuciones, dispersión, boxplots y outliers para precios y fletes.")

    try:
        logger.info("Cargando datos estadísticos.")
        data = load_data()
        render_kpis(data["items_sample"], data["outliers"])
        render_charts(data)
        render_outliers(data["outliers"])
    except Exception as exc:
        logger.exception("Error en página estadística: %s", exc)
        st.error("No se pudo cargar la página de Estadística.")
        st.exception(exc)


if __name__ == "__main__":
    main()
