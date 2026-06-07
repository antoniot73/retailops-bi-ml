"""
Página Streamlit: Calidad de Datos.

Muestra validaciones SQL generadas desde vw_data_quality_summary.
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

from utils.charts import create_bar_chart  # noqa: E402
from utils.db import read_sql  # noqa: E402
from utils.formatting import format_integer  # noqa: E402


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
    return logging.getLogger("retailops.pages.calidad")


def load_quality_data() -> pd.DataFrame:
    """
    Carga vista de calidad de datos.

    Returns:
        DataFrame con validaciones.
    """
    query = """
        SELECT check_name, severity, value, status
        FROM vw_data_quality_summary
        ORDER BY
            CASE severity
                WHEN 'critical' THEN 1
                WHEN 'warning' THEN 2
                ELSE 3
            END,
            check_name;
    """
    return read_sql(query)


def render_quality_kpis(df: pd.DataFrame) -> None:
    """
    Renderiza KPIs de calidad.

    Args:
        df: DataFrame de validaciones.

    Returns:
        None.
    """
    if df.empty:
        st.warning("No hay datos en vw_data_quality_summary.")
        return

    total_checks = len(df)
    pass_checks = len(df[df["status"] == "PASS"])
    review_checks = len(df[df["status"] == "REVIEW"])
    fail_checks = len(df[df["status"] == "FAIL"])

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Validaciones", format_integer(total_checks))
    col2.metric("PASS", format_integer(pass_checks))
    col3.metric("REVIEW", format_integer(review_checks))
    col4.metric("FAIL", format_integer(fail_checks))


def render_quality_chart(df: pd.DataFrame) -> None:
    """
    Renderiza gráfica de validaciones por estado.

    Args:
        df: DataFrame de validaciones.

    Returns:
        None.
    """
    if df.empty:
        return

    status_df = (
        df.groupby(["severity", "status"], as_index=False)
        .size()
        .rename(columns={"size": "count"})
    )

    fig = create_bar_chart(
        status_df,
        x="status",
        y="count",
        title="Validaciones por estado",
        labels={"status": "Estado", "count": "Validaciones"},
    )
    st.plotly_chart(fig, use_container_width=True)


def render_quality_tables(df: pd.DataFrame) -> None:
    """
    Renderiza tablas de calidad separadas por estatus.

    Args:
        df: DataFrame de validaciones.

    Returns:
        None.
    """
    st.markdown("### Controles que requieren revisión")
    review_df = df[df["status"].isin(["REVIEW", "FAIL"])].copy()

    if review_df.empty:
        st.success("No hay controles en REVIEW o FAIL.")
    else:
        st.dataframe(review_df, use_container_width=True)

    with st.expander("Ver todas las validaciones"):
        st.dataframe(df, use_container_width=True)


def render_interpretation() -> None:
    """
    Renderiza explicación ejecutiva del reporte de calidad.

    Returns:
        None.
    """
    st.markdown("### Interpretación")
    st.write(
        "Los controles `critical` deben permanecer en PASS para considerar confiables "
        "las métricas principales. Los controles `warning` no bloquean el dashboard, "
        "pero deben reportarse como hallazgos de calidad del dataset."
    )
    st.write(
        "Ejemplos de warnings esperados en Olist: órdenes sin items, productos sin categoría, "
        "pedidos entregados sin fecha de entrega e inconsistencias temporales."
    )


def main() -> None:
    """
    Orquesta la página de Calidad de Datos.
    """
    logger = configure_logger()
    st.title("🧪 Calidad de Datos")
    st.caption("Validaciones de integridad, duplicados, nulos críticos y anomalías temporales.")

    try:
        logger.info("Cargando datos de calidad.")
        quality_df = load_quality_data()
        render_quality_kpis(quality_df)
        render_quality_chart(quality_df)
        render_quality_tables(quality_df)
        render_interpretation()
    except Exception as exc:
        logger.exception("Error en página calidad: %s", exc)
        st.error("No se pudo cargar la página de Calidad de Datos.")
        st.exception(exc)


if __name__ == "__main__":
    main()
