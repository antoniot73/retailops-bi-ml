"""
Página Streamlit: Predicción ML Delivery Risk.

Esta versión integra:
- base modelable;
- métricas del modelo;
- scores de riesgo;
- diagnóstico de errores;
- recomendaciones de umbral;
- análisis Top-K y lift operativo.

Cumple programación estructurada:
- funciones modulares;
- secuencia clara de ejecución;
- selección con if/elif/else;
- iteración para carga de consultas y renderizado tabular;
- manejo de excepciones;
- logging;
- docstrings completos;
- type annotations.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any, Final

import pandas as pd
import plotly.express as px
import streamlit as st

APP_DIR: Final[Path] = Path(__file__).resolve().parents[1]
if str(APP_DIR) not in sys.path:
    sys.path.append(str(APP_DIR))

from utils.charts import create_bar_chart, create_histogram  # noqa: E402
from utils.db import read_sql  # noqa: E402
from utils.formatting import format_decimal, format_integer, format_percent  # noqa: E402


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
    return logging.getLogger("retailops.pages.ml")


def safe_read_sql(name: str, query: str, logger: logging.Logger) -> pd.DataFrame:
    """
    Ejecuta una consulta SQL de forma defensiva.

    Args:
        name: Nombre lógico del dataset consultado.
        query: Consulta SQL.
        logger: Logger activo.

    Returns:
        DataFrame con resultados. Si falla, regresa un DataFrame vacío.
    """
    try:
        dataframe = read_sql(query)
        logger.info("Dataset cargado: %s | filas=%d", name, len(dataframe))
        return dataframe
    except Exception as exc:
        logger.warning("No se pudo cargar %s: %s", name, exc)
        return pd.DataFrame()


def load_ml_data(logger: logging.Logger) -> dict[str, pd.DataFrame]:
    """
    Carga todos los datasets de la página ML.

    Args:
        logger: Logger activo.

    Returns:
        Diccionario con DataFrames usados por la página.
    """
    queries: dict[str, str] = {
        "training_summary": """
            SELECT
                COUNT(*) AS total_rows,
                AVG(late_delivery::NUMERIC) AS late_delivery_rate,
                AVG(total_price) AS avg_total_price,
                AVG(total_freight) AS avg_total_freight,
                AVG(estimated_days) AS avg_estimated_days
            FROM vw_ml_training_dataset;
        """,
        "training_by_state": """
            SELECT customer_state,
                   COUNT(*) AS total_orders,
                   AVG(late_delivery::NUMERIC) AS late_delivery_rate
            FROM vw_ml_training_dataset
            GROUP BY customer_state
            ORDER BY late_delivery_rate DESC NULLS LAST;
        """,
        "training_by_category": """
            SELECT main_category,
                   COUNT(*) AS total_orders,
                   AVG(late_delivery::NUMERIC) AS late_delivery_rate
            FROM vw_ml_training_dataset
            GROUP BY main_category
            HAVING COUNT(*) >= 100
            ORDER BY late_delivery_rate DESC NULLS LAST
            LIMIT 20;
        """,
        "feature_sample": """
            SELECT total_price, total_freight, freight_ratio, estimated_days,
                   shipping_limit_days, late_delivery
            FROM vw_ml_training_dataset
            WHERE total_price IS NOT NULL
              AND total_freight IS NOT NULL
            LIMIT 50000;
        """,
        "risk_summary": "SELECT * FROM vw_ml_risk_summary;",
        "risk_by_state": """
            SELECT customer_state, scored_orders, avg_probability_late, high_risk_orders
            FROM vw_ml_risk_by_state
            ORDER BY avg_probability_late DESC NULLS LAST;
        """,
        "risk_by_category": """
            SELECT main_category, scored_orders, avg_probability_late, high_risk_orders
            FROM vw_ml_risk_by_category
            WHERE scored_orders >= 100
            ORDER BY avg_probability_late DESC NULLS LAST
            LIMIT 20;
        """,
        "model_metrics": "SELECT * FROM vw_ml_model_metrics_latest;",
        "high_risk_orders": "SELECT * FROM vw_ml_high_risk_orders LIMIT 100;",
        "score_sample": """
            SELECT probability_late, risk_band
            FROM ml_delivery_risk_scores
            LIMIT 50000;
        """,
        "risk_band_error": """
            SELECT *
            FROM ml_risk_band_error_analysis
            ORDER BY
                CASE
                    WHEN risk_band = 'high' THEN 1
                    WHEN risk_band = 'medium' THEN 2
                    WHEN risk_band = 'low' THEN 3
                    ELSE 4
                END;
        """,
        "threshold_recommendations": """
            SELECT *
            FROM ml_threshold_recommendations
            ORDER BY
                CASE
                    WHEN strategy_name = 'current_threshold' THEN 1
                    WHEN strategy_name = 'precision_floor_15' THEN 2
                    WHEN strategy_name = 'max_f2' THEN 3
                    WHEN strategy_name = 'max_f1' THEN 4
                    WHEN strategy_name = 'precision_floor_20' THEN 5
                    WHEN strategy_name = 'precision_floor_10' THEN 6
                    ELSE 7
                END;
        """,
        "threshold_curve": """
            SELECT threshold,
                   precision_score,
                   recall_score,
                   f1_score,
                   fbeta_score,
                   false_positives,
                   false_negatives
            FROM ml_threshold_error_analysis
            ORDER BY threshold;
        """,
        "topk_lift": """
            SELECT *
            FROM ml_topk_lift_analysis
            ORDER BY top_percentage;
        """,
    }

    data: dict[str, pd.DataFrame] = {}

    for name, query in queries.items():
        data[name] = safe_read_sql(name, query, logger)

    return data


def _safe_number(value: Any, default: float = 0.0) -> float:
    """
    Convierte valores a float evitando errores por nulos o tipos incompatibles.

    Args:
        value: Valor de entrada.
        default: Valor por defecto.

    Returns:
        Valor numérico seguro.
    """
    if value is None:
        return default

    try:
        return float(value)
    except (TypeError, ValueError, ArithmeticError):
        return default


def find_strategy_row(
    recommendations_df: pd.DataFrame,
    strategy_name: str,
) -> pd.Series | None:
    """
    Busca una estrategia dentro de la tabla de recomendaciones.

    Args:
        recommendations_df: DataFrame con recomendaciones.
        strategy_name: Nombre de la estrategia requerida.

    Returns:
        Serie de pandas si existe la estrategia; None si no existe.
    """
    if recommendations_df.empty or "strategy_name" not in recommendations_df.columns:
        return None

    filtered = recommendations_df[recommendations_df["strategy_name"] == strategy_name]

    if filtered.empty:
        return None

    return filtered.iloc[0]


def render_training_summary(summary_df: pd.DataFrame) -> None:
    """
    Renderiza resumen de la base modelable.

    Args:
        summary_df: DataFrame con resumen de entrenamiento.

    Returns:
        None.
    """
    if summary_df.empty:
        st.warning("No hay datos en `vw_ml_training_dataset`.")
        return

    row = summary_df.iloc[0]
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Pedidos modelables", format_integer(row.get("total_rows")))
    col2.metric("Tasa tardía histórica", format_percent(row.get("late_delivery_rate")))
    col3.metric("Precio promedio orden", format_decimal(row.get("avg_total_price")))
    col4.metric("Flete promedio orden", format_decimal(row.get("avg_total_freight")))


def render_training_charts(data: dict[str, pd.DataFrame]) -> None:
    """
    Renderiza visualizaciones históricas del target y variables.

    Args:
        data: Diccionario de DataFrames.

    Returns:
        None.
    """
    state_df = data.get("training_by_state", pd.DataFrame())
    category_df = data.get("training_by_category", pd.DataFrame())
    feature_df = data.get("feature_sample", pd.DataFrame())

    st.markdown("### Base histórica modelable")

    if not state_df.empty and not category_df.empty:
        col1, col2 = st.columns(2)

        with col1:
            fig_state = create_bar_chart(
                state_df.sort_values("late_delivery_rate", ascending=True),
                x="customer_state",
                y="late_delivery_rate",
                title="Tasa tardía histórica por estado",
                orientation="h",
                labels={"customer_state": "Estado", "late_delivery_rate": "Tasa tardía"},
            )
            st.plotly_chart(fig_state, use_container_width=True)

        with col2:
            fig_category = create_bar_chart(
                category_df.sort_values("late_delivery_rate", ascending=True),
                x="main_category",
                y="late_delivery_rate",
                title="Tasa tardía histórica por categoría",
                orientation="h",
                labels={"main_category": "Categoría", "late_delivery_rate": "Tasa tardía"},
            )
            st.plotly_chart(fig_category, use_container_width=True)
    else:
        st.info("No se pudieron cargar las tasas históricas por estado/categoría.")

    if not feature_df.empty:
        col3, col4 = st.columns(2)

        with col3:
            fig_price = create_histogram(
                feature_df,
                x="total_price",
                title="Distribución de precio total por orden",
                nbins=60,
                labels={"total_price": "Precio total"},
            )
            st.plotly_chart(fig_price, use_container_width=True)

        with col4:
            fig_estimated = create_histogram(
                feature_df,
                x="estimated_days",
                title="Distribución de días estimados de entrega",
                nbins=40,
                labels={"estimated_days": "Días estimados"},
            )
            st.plotly_chart(fig_estimated, use_container_width=True)


def render_model_metrics(metrics_df: pd.DataFrame) -> bool:
    """
    Renderiza métricas principales del modelo.

    Args:
        metrics_df: DataFrame con métricas.

    Returns:
        True si existen métricas; False si no.
    """
    st.markdown("### Métricas del modelo")

    if metrics_df.empty:
        st.info(
            "Todavía no hay métricas en `ml_model_metrics`. "
            "Ejecuta la fase ML para entrenar el modelo."
        )
        st.code("python src/ml/run_ml_pipeline.py", language="bash")
        return False

    row = metrics_df.iloc[0]
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Versión", str(row.get("model_version", "N/D"))[-18:])
    col2.metric("ROC-AUC", format_decimal(row.get("roc_auc"), 4))
    col3.metric("Recall", format_percent(row.get("recall_score")))
    col4.metric("Precision", format_percent(row.get("precision_score")))

    col5, col6, col7 = st.columns(3)
    col5.metric("PR-AUC", format_decimal(row.get("average_precision"), 4))
    col6.metric("F1", format_decimal(row.get("f1_score"), 4))
    col7.metric("Umbral original", format_decimal(row.get("threshold"), 4))

    with st.expander("Ver registro completo de métricas"):
        st.dataframe(metrics_df, use_container_width=True)

    return True


def render_prediction_outputs(data: dict[str, pd.DataFrame]) -> None:
    """
    Renderiza scores y rankings si ya existen predicciones.

    Args:
        data: Diccionario de DataFrames.

    Returns:
        None.
    """
    risk_summary_df = data.get("risk_summary", pd.DataFrame())
    risk_by_state_df = data.get("risk_by_state", pd.DataFrame())
    risk_by_category_df = data.get("risk_by_category", pd.DataFrame())
    high_risk_df = data.get("high_risk_orders", pd.DataFrame())
    score_sample_df = data.get("score_sample", pd.DataFrame())

    if risk_summary_df.empty or risk_summary_df.iloc[0].get("scored_orders", 0) in [0, None]:
        st.info("El modelo puede estar entrenado, pero aún no hay scores cargados.")
        st.code("python src/ml/predict_orders.py", language="bash")
        return

    st.markdown("### Scores de riesgo cargados")
    row = risk_summary_df.iloc[0]
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Pedidos scoreados", format_integer(row.get("scored_orders")))
    col2.metric("Score promedio", format_percent(row.get("avg_probability_late")))
    col3.metric("Alto riesgo", format_integer(row.get("high_risk_orders")))
    col4.metric("Riesgo medio", format_integer(row.get("medium_risk_orders")))

    if not score_sample_df.empty:
        fig_scores = create_histogram(
            score_sample_df,
            x="probability_late",
            title="Distribución del score de riesgo de entrega tardía",
            nbins=50,
            labels={"probability_late": "Score de riesgo"},
        )
        st.plotly_chart(fig_scores, use_container_width=True)

    if not risk_by_state_df.empty and not risk_by_category_df.empty:
        col5, col6 = st.columns(2)

        with col5:
            fig_state = create_bar_chart(
                risk_by_state_df.sort_values("avg_probability_late", ascending=True),
                x="customer_state",
                y="avg_probability_late",
                title="Riesgo promedio predicho por estado",
                orientation="h",
                labels={
                    "customer_state": "Estado",
                    "avg_probability_late": "Score promedio",
                },
            )
            st.plotly_chart(fig_state, use_container_width=True)

        with col6:
            fig_category = create_bar_chart(
                risk_by_category_df.sort_values("avg_probability_late", ascending=True),
                x="main_category",
                y="avg_probability_late",
                title="Riesgo promedio predicho por categoría",
                orientation="h",
                labels={
                    "main_category": "Categoría",
                    "avg_probability_late": "Score promedio",
                },
            )
            st.plotly_chart(fig_category, use_container_width=True)

    if not high_risk_df.empty:
        st.markdown("### Pedidos de alto riesgo")
        st.dataframe(high_risk_df, use_container_width=True)


def render_risk_band_diagnostics(risk_band_df: pd.DataFrame) -> None:
    """
    Renderiza diagnóstico por banda de riesgo.

    Args:
        risk_band_df: DataFrame con métricas por banda.

    Returns:
        None.
    """
    st.markdown("### Diagnóstico por banda de riesgo")

    if risk_band_df.empty:
        st.info(
            "No hay diagnóstico por banda. Ejecuta: "
            "`python src/ml/run_ml_error_adjustment.py`."
        )
        return

    display_df = risk_band_df.copy()
    percentage_columns = ["real_late_rate", "baseline_late_rate", "late_capture_rate"]

    for column in percentage_columns:
        if column in display_df.columns:
            display_df[column] = display_df[column].apply(lambda value: format_percent(value))

    if "lift_vs_baseline" in display_df.columns:
        display_df["lift_vs_baseline"] = display_df["lift_vs_baseline"].apply(
            lambda value: f"{_safe_number(value):.2f}x"
        )

    col1, col2 = st.columns(2)

    with col1:
        fig_late_rate = create_bar_chart(
            risk_band_df.sort_values("real_late_rate", ascending=True),
            x="risk_band",
            y="real_late_rate",
            title="Tasa real de retraso por banda",
            orientation="h",
            labels={"risk_band": "Banda", "real_late_rate": "Tasa real tardía"},
        )
        st.plotly_chart(fig_late_rate, use_container_width=True)

    with col2:
        fig_lift = create_bar_chart(
            risk_band_df.sort_values("lift_vs_baseline", ascending=True),
            x="risk_band",
            y="lift_vs_baseline",
            title="Lift vs tasa base por banda",
            orientation="h",
            labels={"risk_band": "Banda", "lift_vs_baseline": "Lift"},
        )
        st.plotly_chart(fig_lift, use_container_width=True)

    st.dataframe(display_df, use_container_width=True)


def render_threshold_diagnostics(
    recommendations_df: pd.DataFrame,
    threshold_curve_df: pd.DataFrame,
) -> None:
    """
    Renderiza recomendaciones de umbral y curva de trade-off.

    Args:
        recommendations_df: DataFrame con estrategias recomendadas.
        threshold_curve_df: DataFrame con métricas por umbral.

    Returns:
        None.
    """
    st.markdown("### Ajuste de umbral")

    if recommendations_df.empty:
        st.info(
            "No hay recomendaciones de umbral. Ejecuta: "
            "`python src/ml/run_ml_error_adjustment.py`."
        )
        return

    current_row = find_strategy_row(recommendations_df, "current_threshold")
    f2_row = find_strategy_row(recommendations_df, "max_f2")
    precision_15_row = find_strategy_row(recommendations_df, "precision_floor_15")

    selected_rows: list[tuple[str, pd.Series | None]] = [
        ("Actual", current_row),
        ("Operativo balanceado", precision_15_row),
        ("Máximo F2", f2_row),
    ]

    columns = st.columns(3)

    for index, (label, row) in enumerate(selected_rows):
        with columns[index]:
            if row is None:
                st.metric(label, "N/D")
            else:
                st.metric(label, f"thr={_safe_number(row.get('threshold')):.2f}")
                st.caption(
                    "Precision "
                    + format_percent(row.get("precision_score"))
                    + " | Recall "
                    + format_percent(row.get("recall_score"))
                    + " | F2 "
                    + format_decimal(row.get("fbeta_score"), 4)
                )

    if current_row is not None and f2_row is not None:
        current_fp = int(_safe_number(current_row.get("false_positives")))
        f2_fp = int(_safe_number(f2_row.get("false_positives")))
        current_fn = int(_safe_number(current_row.get("false_negatives")))
        f2_fn = int(_safe_number(f2_row.get("false_negatives")))
        fp_delta = f2_fp - current_fp
        fn_delta = current_fn - f2_fn

        st.info(
            "El umbral `max_f2` aumenta la detección de retrasos, pero también eleva "
            f"las falsas alarmas. Frente al umbral actual, reduce falsos negativos en "
            f"{format_integer(fn_delta)} pedidos y agrega {format_integer(fp_delta)} "
            "falsos positivos. Por eso conviene usarlo solo si la prioridad operativa "
            "es capturar más retrasos, aceptando más revisiones manuales."
        )

    display_df = recommendations_df.copy()
    percent_columns = ["precision_score", "recall_score"]

    for column in percent_columns:
        if column in display_df.columns:
            display_df[column] = display_df[column].apply(lambda value: format_percent(value))

    for column in ["f1_score", "fbeta_score", "threshold"]:
        if column in display_df.columns:
            display_df[column] = display_df[column].apply(lambda value: format_decimal(value, 4))

    st.dataframe(display_df, use_container_width=True)

    if not threshold_curve_df.empty:
        long_df = threshold_curve_df.melt(
            id_vars=["threshold"],
            value_vars=["precision_score", "recall_score", "fbeta_score"],
            var_name="metric",
            value_name="value",
        )
        fig_threshold = px.line(
            long_df,
            x="threshold",
            y="value",
            color="metric",
            markers=True,
            title="Trade-off entre precision, recall y F2 por umbral",
            labels={"threshold": "Umbral", "value": "Métrica", "metric": "Métrica"},
        )
        fig_threshold.update_layout(hovermode="x unified")
        st.plotly_chart(fig_threshold, use_container_width=True)


def render_topk_diagnostics(topk_df: pd.DataFrame) -> None:
    """
    Renderiza análisis Top-K operativo.

    Args:
        topk_df: DataFrame con precision@k, recall@k y lift@k.

    Returns:
        None.
    """
    st.markdown("### Top-K operativo")

    if topk_df.empty:
        st.info(
            "No hay análisis Top-K. Ejecuta: "
            "`python src/ml/run_ml_error_adjustment.py`."
        )
        return

    top10 = topk_df[
        topk_df["top_percentage"].round(2) == 0.10
    ]

    if not top10.empty:
        row = top10.iloc[0]
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Top 10% pedidos", format_integer(row.get("top_n_orders")))
        col2.metric("Precision@10%", format_percent(row.get("precision_at_k")))
        col3.metric("Recall@10%", format_percent(row.get("recall_at_k")))
        col4.metric("Lift@10%", f"{_safe_number(row.get('lift_at_k')):.2f}x")

    plot_df = topk_df.copy()
    plot_df["top_percentage_label"] = plot_df["top_percentage"].apply(
        lambda value: f"Top {int(round(_safe_number(value) * 100))}%"
    )

    col5, col6 = st.columns(2)

    with col5:
        fig_lift = create_bar_chart(
            plot_df,
            x="top_percentage_label",
            y="lift_at_k",
            title="Lift por segmento Top-K",
            orientation="v",
            labels={"top_percentage_label": "Segmento", "lift_at_k": "Lift"},
        )
        st.plotly_chart(fig_lift, use_container_width=True)

    with col6:
        fig_recall = create_bar_chart(
            plot_df,
            x="top_percentage_label",
            y="recall_at_k",
            title="Recall acumulado por segmento Top-K",
            orientation="v",
            labels={"top_percentage_label": "Segmento", "recall_at_k": "Recall"},
        )
        st.plotly_chart(fig_recall, use_container_width=True)

    display_df = topk_df.copy()

    for column in ["top_percentage", "precision_at_k", "recall_at_k", "baseline_late_rate"]:
        if column in display_df.columns:
            display_df[column] = display_df[column].apply(lambda value: format_percent(value))

    if "lift_at_k" in display_df.columns:
        display_df["lift_at_k"] = display_df["lift_at_k"].apply(
            lambda value: f"{_safe_number(value):.2f}x"
        )

    st.dataframe(display_df, use_container_width=True)


def render_error_adjustment_outputs(data: dict[str, pd.DataFrame]) -> None:
    """
    Renderiza toda la sección de ajuste de errores ML.

    Args:
        data: Diccionario de DataFrames.

    Returns:
        None.
    """
    st.markdown("---")
    st.header("🔎 Ajuste de errores y priorización operativa")

    st.write(
        "Esta sección evalúa falsos positivos, falsos negativos, umbrales y Top-K. "
        "La recomendación principal es presentar el modelo como un ranking de riesgo, "
        "no como una predicción perfecta por pedido."
    )

    tabs = st.tabs(
        [
            "Bandas de riesgo",
            "Umbrales",
            "Top-K operativo",
        ]
    )

    with tabs[0]:
        render_risk_band_diagnostics(data.get("risk_band_error", pd.DataFrame()))

    with tabs[1]:
        render_threshold_diagnostics(
            data.get("threshold_recommendations", pd.DataFrame()),
            data.get("threshold_curve", pd.DataFrame()),
        )

    with tabs[2]:
        render_topk_diagnostics(data.get("topk_lift", pd.DataFrame()))


def render_business_interpretation(data: dict[str, pd.DataFrame]) -> None:
    """
    Muestra interpretación ejecutiva de la página ML.

    Args:
        data: Diccionario de DataFrames.

    Returns:
        None.
    """
    topk_df = data.get("topk_lift", pd.DataFrame())
    recommendations_df = data.get("threshold_recommendations", pd.DataFrame())

    st.markdown("### Lectura ejecutiva")

    if not topk_df.empty:
        top10 = topk_df[topk_df["top_percentage"].round(2) == 0.10]

        if not top10.empty:
            row = top10.iloc[0]
            st.success(
                "El modelo funciona mejor como priorizador: el Top 10% de pedidos "
                f"con mayor score concentra {format_percent(row.get('recall_at_k'))} "
                f"de los retrasos reales y tiene un lift de "
                f"{_safe_number(row.get('lift_at_k')):.2f}x frente a la tasa base."
            )

    precision_15_row = find_strategy_row(recommendations_df, "precision_floor_15")
    max_f2_row = find_strategy_row(recommendations_df, "max_f2")

    if precision_15_row is not None and max_f2_row is not None:
        st.write(
            "Para alertas operativas amplias, el umbral `precision_floor_15` es una "
            "opción prudente porque mantiene precisión mínima de 15% y mejora recall. "
            "El umbral `max_f2` puede usarse cuando el costo de no detectar un retraso "
            "sea mayor que el costo de revisar falsos positivos."
        )
    else:
        st.write(
            "Ejecuta `python src/ml/run_ml_error_adjustment.py` para activar "
            "diagnósticos de umbral y Top-K dentro del dashboard."
        )


def main() -> None:
    """
    Orquesta la página ML.

    Returns:
        None.
    """
    logger = configure_logger()
    st.title("🤖 Predicción ML: Delivery Risk")
    st.caption("Modelo supervisado para estimar y priorizar riesgo de entrega tardía.")

    try:
        data = load_ml_data(logger)
        render_training_summary(data["training_summary"])
        render_training_charts(data)
        model_ready = render_model_metrics(data["model_metrics"])

        if model_ready:
            render_prediction_outputs(data)
            render_error_adjustment_outputs(data)

        render_business_interpretation(data)

    except Exception as exc:
        logger.exception("Error en página ML: %s", exc)
        st.error("No se pudo cargar la página de Predicción ML.")
        st.exception(exc)


if __name__ == "__main__":
    main()
