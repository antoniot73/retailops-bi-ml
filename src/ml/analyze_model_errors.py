
"""
Análisis y ajuste de errores del modelo ML Delivery Risk.

Este módulo calcula métricas de error sobre el modelo vigente:
- desempeño por banda de riesgo;
- matriz de confusión con el umbral actual;
- búsqueda de umbral óptimo por F-beta;
- métricas Precision@TopK, Recall@TopK y Lift@TopK;
- exportación a CSV/JSON y carga de diagnósticos en PostgreSQL.

Cumple programación estructurada:
- funciones modulares;
- secuencia clara;
- selección con if/elif/else;
- iteración para umbrales, bandas y Top-K;
- manejo de excepciones;
- logging;
- docstrings completos;
- type annotations;
- reporte claro en consola.
"""

from __future__ import annotations

import json
import logging
import math
import sys
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Final

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine


CURRENT_FILE: Final[Path] = Path(__file__).resolve()
SRC_DIR: Final[Path] = CURRENT_FILE.parents[1]

if str(SRC_DIR) not in sys.path:
    sys.path.append(str(SRC_DIR))

from config import LOGS_DIR, REPORTS_DIR, get_database_url  # noqa: E402


LOG_FILE: Final[Path] = LOGS_DIR / "ml_error_adjustment.log"

RISK_BAND_TABLE: Final[str] = "ml_risk_band_error_analysis"
THRESHOLD_TABLE: Final[str] = "ml_threshold_error_analysis"
TOPK_TABLE: Final[str] = "ml_topk_lift_analysis"
RECOMMENDATION_TABLE: Final[str] = "ml_threshold_recommendations"

RISK_BAND_CSV: Final[Path] = REPORTS_DIR / "ml_risk_band_error_analysis.csv"
THRESHOLD_CSV: Final[Path] = REPORTS_DIR / "ml_threshold_error_analysis.csv"
TOPK_CSV: Final[Path] = REPORTS_DIR / "ml_topk_lift_analysis.csv"
SUMMARY_JSON: Final[Path] = REPORTS_DIR / "ml_error_adjustment_summary.json"

THRESHOLD_START: Final[float] = 0.05
THRESHOLD_END: Final[float] = 0.95
THRESHOLD_STEP: Final[float] = 0.01
FBETA_BETA: Final[float] = 2.0
TOPK_PERCENTAGES: Final[list[float]] = [0.05, 0.10, 0.20, 0.30]


@dataclass(frozen=True)
class ModelContext:
    """
    Contexto del modelo más reciente.

    Attributes:
        model_version: Identificador del modelo.
        threshold: Umbral vigente guardado en ml_model_metrics.
        trained_at: Fecha/hora de entrenamiento registrada.
    """

    model_version: str
    threshold: float
    trained_at: str


@dataclass(frozen=True)
class ConfusionCounts:
    """
    Conteos de matriz de confusión.

    Attributes:
        true_positives: Casos tardíos correctamente marcados como tardíos.
        false_positives: Casos no tardíos marcados como tardíos.
        false_negatives: Casos tardíos no detectados por el modelo.
        true_negatives: Casos no tardíos correctamente marcados como no tardíos.
    """

    true_positives: int
    false_positives: int
    false_negatives: int
    true_negatives: int


def configure_logger() -> logging.Logger:
    """
    Configura logging para consola y archivo.

    Returns:
        Logger configurado para la fase de ajuste de errores ML.
    """
    LOGS_DIR.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("retailops.ml.error_adjustment")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    file_handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)

    return logger


def create_sqlalchemy_engine(database_url: str) -> Engine:
    """
    Crea un engine SQLAlchemy.

    Args:
        database_url: Cadena de conexión PostgreSQL.

    Returns:
        Engine SQLAlchemy.

    Raises:
        RuntimeError: Si falla la creación del engine.
    """
    try:
        return create_engine(database_url, pool_pre_ping=True)
    except Exception as exc:
        raise RuntimeError(f"No se pudo crear el engine SQLAlchemy: {exc}") from exc


def get_latest_model_context(engine: Engine) -> ModelContext:
    """
    Obtiene el modelo más reciente desde ml_model_metrics.

    Args:
        engine: Engine SQLAlchemy activo.

    Returns:
        Contexto del modelo más reciente.

    Raises:
        RuntimeError: Si no existe modelo registrado.
    """
    query = text(
        """
        SELECT model_version,
               threshold,
               trained_at
        FROM ml_model_metrics
        ORDER BY trained_at DESC
        LIMIT 1
        """
    )

    try:
        with engine.connect() as connection:
            row = connection.execute(query).mappings().first()
    except Exception as exc:
        raise RuntimeError(f"No se pudo leer ml_model_metrics: {exc}") from exc

    if row is None:
        raise RuntimeError("No hay modelos registrados en ml_model_metrics.")

    return ModelContext(
        model_version=str(row["model_version"]),
        threshold=float(row["threshold"]),
        trained_at=str(row["trained_at"]),
    )


def load_scored_dataset(engine: Engine, model_version: str) -> pd.DataFrame:
    """
    Carga scores ML unidos con el target real.

    Args:
        engine: Engine SQLAlchemy activo.
        model_version: Modelo a evaluar.

    Returns:
        DataFrame con order_id, probability_late, risk_band y late_delivery.

    Raises:
        RuntimeError: Si la consulta falla o no regresa datos.
    """
    query = text(
        """
        SELECT
            s.order_id,
            s.model_version,
            CAST(s.probability_late AS FLOAT) AS probability_late,
            s.risk_band,
            CAST(t.late_delivery AS INTEGER) AS late_delivery
        FROM ml_delivery_risk_scores s
        INNER JOIN ml_delivery_training_dataset t
            ON s.order_id = t.order_id
        WHERE s.model_version = :model_version
        """
    )

    try:
        dataframe = pd.read_sql_query(
            sql=query,
            con=engine,
            params={"model_version": model_version},
        )
    except Exception as exc:
        raise RuntimeError(f"No se pudo cargar dataset de scores: {exc}") from exc

    if dataframe.empty:
        raise RuntimeError(
            f"No hay scores disponibles para model_version={model_version}."
        )

    required_columns = {
        "order_id",
        "model_version",
        "probability_late",
        "risk_band",
        "late_delivery",
    }
    missing_columns = required_columns.difference(dataframe.columns)

    if missing_columns:
        raise RuntimeError(
            "Faltan columnas en el dataset de evaluación: "
            + ", ".join(sorted(missing_columns))
        )

    dataframe["late_delivery"] = dataframe["late_delivery"].astype(int)
    dataframe["probability_late"] = dataframe["probability_late"].astype(float)

    return dataframe


def safe_divide(numerator: float, denominator: float) -> float:
    """
    Divide de forma segura evitando división entre cero.

    Args:
        numerator: Numerador.
        denominator: Denominador.

    Returns:
        Resultado de la división o 0.0 si el denominador es cero.
    """
    if denominator == 0:
        return 0.0

    return float(numerator / denominator)


def calculate_confusion_counts(
    y_true: pd.Series,
    y_score: pd.Series,
    threshold: float,
) -> ConfusionCounts:
    """
    Calcula matriz de confusión para un umbral dado.

    Args:
        y_true: Serie con etiqueta real 0/1.
        y_score: Serie con score de riesgo.
        threshold: Umbral de decisión.

    Returns:
        Conteos TP, FP, FN y TN.
    """
    y_pred = (y_score >= threshold).astype(int)

    true_positives = int(((y_pred == 1) & (y_true == 1)).sum())
    false_positives = int(((y_pred == 1) & (y_true == 0)).sum())
    false_negatives = int(((y_pred == 0) & (y_true == 1)).sum())
    true_negatives = int(((y_pred == 0) & (y_true == 0)).sum())

    return ConfusionCounts(
        true_positives=true_positives,
        false_positives=false_positives,
        false_negatives=false_negatives,
        true_negatives=true_negatives,
    )


def calculate_metrics_from_confusion(
    counts: ConfusionCounts,
    beta: float = FBETA_BETA,
) -> dict[str, float]:
    """
    Calcula métricas a partir de matriz de confusión.

    Args:
        counts: Conteos de matriz de confusión.
        beta: Peso de recall para F-beta.

    Returns:
        Diccionario de métricas.
    """
    tp = counts.true_positives
    fp = counts.false_positives
    fn = counts.false_negatives
    tn = counts.true_negatives

    precision = safe_divide(tp, tp + fp)
    recall = safe_divide(tp, tp + fn)
    specificity = safe_divide(tn, tn + fp)
    false_positive_rate = safe_divide(fp, fp + tn)
    false_negative_rate = safe_divide(fn, fn + tp)
    f1 = safe_divide(2 * precision * recall, precision + recall)

    beta_squared = beta**2
    fbeta = safe_divide(
        (1 + beta_squared) * precision * recall,
        (beta_squared * precision) + recall,
    )

    return {
        "precision_score": precision,
        "recall_score": recall,
        "specificity": specificity,
        "false_positive_rate": false_positive_rate,
        "false_negative_rate": false_negative_rate,
        "f1_score": f1,
        "fbeta_score": fbeta,
    }


def build_threshold_grid(start: float, end: float, step: float) -> list[float]:
    """
    Construye una lista de umbrales.

    Args:
        start: Umbral inicial.
        end: Umbral final.
        step: Incremento.

    Returns:
        Lista de umbrales redondeados a 4 decimales.
    """
    thresholds: list[float] = []
    current = start

    while current <= end + 1e-9:
        thresholds.append(round(current, 4))
        current += step

    return thresholds


def analyze_thresholds(
    dataframe: pd.DataFrame,
    model_context: ModelContext,
) -> pd.DataFrame:
    """
    Evalúa métricas para una rejilla de umbrales.

    Args:
        dataframe: Dataset con scores y etiqueta real.
        model_context: Contexto del modelo.

    Returns:
        DataFrame con una fila por umbral.
    """
    rows: list[dict[str, Any]] = []
    y_true = dataframe["late_delivery"]
    y_score = dataframe["probability_late"]
    total_rows = len(dataframe)
    generated_at = datetime.now(timezone.utc).isoformat()

    for threshold in build_threshold_grid(
        THRESHOLD_START,
        THRESHOLD_END,
        THRESHOLD_STEP,
    ):
        counts = calculate_confusion_counts(y_true, y_score, threshold)
        metrics = calculate_metrics_from_confusion(counts)

        predicted_positive = counts.true_positives + counts.false_positives
        predicted_negative = counts.true_negatives + counts.false_negatives

        rows.append(
            {
                "generated_at": generated_at,
                "model_version": model_context.model_version,
                "threshold": threshold,
                "total_rows": total_rows,
                "predicted_positive": predicted_positive,
                "predicted_negative": predicted_negative,
                "true_positives": counts.true_positives,
                "false_positives": counts.false_positives,
                "false_negatives": counts.false_negatives,
                "true_negatives": counts.true_negatives,
                "precision_score": metrics["precision_score"],
                "recall_score": metrics["recall_score"],
                "specificity": metrics["specificity"],
                "false_positive_rate": metrics["false_positive_rate"],
                "false_negative_rate": metrics["false_negative_rate"],
                "f1_score": metrics["f1_score"],
                "fbeta_score": metrics["fbeta_score"],
            }
        )

    return pd.DataFrame(rows)


def analyze_risk_bands(
    dataframe: pd.DataFrame,
    model_context: ModelContext,
) -> pd.DataFrame:
    """
    Analiza concentración de retrasos por banda de riesgo.

    Args:
        dataframe: Dataset con scores y etiqueta real.
        model_context: Contexto del modelo.

    Returns:
        DataFrame con desempeño por banda.
    """
    baseline_late_rate = float(dataframe["late_delivery"].mean())
    total_late = int(dataframe["late_delivery"].sum())
    generated_at = datetime.now(timezone.utc).isoformat()

    grouped = (
        dataframe.groupby("risk_band", dropna=False)
        .agg(
            total_orders=("order_id", "count"),
            real_late_orders=("late_delivery", "sum"),
            avg_score=("probability_late", "mean"),
            min_score=("probability_late", "min"),
            max_score=("probability_late", "max"),
        )
        .reset_index()
    )

    grouped["generated_at"] = generated_at
    grouped["model_version"] = model_context.model_version
    grouped["real_late_rate"] = grouped.apply(
        lambda row: safe_divide(row["real_late_orders"], row["total_orders"]),
        axis=1,
    )
    grouped["baseline_late_rate"] = baseline_late_rate
    grouped["lift_vs_baseline"] = grouped["real_late_rate"].apply(
        lambda value: safe_divide(value, baseline_late_rate)
    )
    grouped["late_capture_rate"] = grouped["real_late_orders"].apply(
        lambda value: safe_divide(value, total_late)
    )

    risk_order = {"high": 1, "medium": 2, "low": 3}
    grouped["risk_order"] = grouped["risk_band"].map(risk_order).fillna(99)
    grouped = grouped.sort_values(["risk_order", "risk_band"]).drop(columns=["risk_order"])

    ordered_columns = [
        "generated_at",
        "model_version",
        "risk_band",
        "total_orders",
        "real_late_orders",
        "real_late_rate",
        "baseline_late_rate",
        "lift_vs_baseline",
        "late_capture_rate",
        "avg_score",
        "min_score",
        "max_score",
    ]

    return grouped[ordered_columns]


def analyze_topk(
    dataframe: pd.DataFrame,
    model_context: ModelContext,
    percentages: list[float],
) -> pd.DataFrame:
    """
    Calcula Precision@TopK, Recall@TopK y Lift@TopK.

    Args:
        dataframe: Dataset con scores y etiqueta real.
        model_context: Contexto del modelo.
        percentages: Porcentajes Top-K a evaluar.

    Returns:
        DataFrame con métricas por porcentaje.
    """
    sorted_df = dataframe.sort_values("probability_late", ascending=False).reset_index(drop=True)
    total_rows = len(sorted_df)
    total_late = int(sorted_df["late_delivery"].sum())
    baseline_late_rate = float(sorted_df["late_delivery"].mean())
    generated_at = datetime.now(timezone.utc).isoformat()

    rows: list[dict[str, Any]] = []

    for percentage in percentages:
        top_n = int(math.ceil(total_rows * percentage))
        top_n = max(1, min(top_n, total_rows))

        top_df = sorted_df.iloc[:top_n]
        late_in_top = int(top_df["late_delivery"].sum())
        precision_at_k = safe_divide(late_in_top, top_n)
        recall_at_k = safe_divide(late_in_top, total_late)
        lift_at_k = safe_divide(precision_at_k, baseline_late_rate)

        rows.append(
            {
                "generated_at": generated_at,
                "model_version": model_context.model_version,
                "top_percentage": percentage,
                "top_n_orders": top_n,
                "late_orders_in_top": late_in_top,
                "precision_at_k": precision_at_k,
                "recall_at_k": recall_at_k,
                "lift_at_k": lift_at_k,
                "baseline_late_rate": baseline_late_rate,
                "min_score_in_top": float(top_df["probability_late"].min()),
                "max_score_in_top": float(top_df["probability_late"].max()),
            }
        )

    return pd.DataFrame(rows)


def select_recommended_thresholds(
    threshold_analysis: pd.DataFrame,
    model_context: ModelContext,
) -> pd.DataFrame:
    """
    Selecciona recomendaciones operativas de umbral.

    Estrategias:
    - current_threshold: umbral actual del modelo.
    - max_f2: maximiza F-beta con beta=2.
    - max_f1: maximiza F1.
    - precision_floor_10: mayor recall con precision >= 10%.
    - precision_floor_15: mayor recall con precision >= 15%, si existe.
    - precision_floor_20: mayor recall con precision >= 20%, si existe.

    Args:
        threshold_analysis: Tabla de evaluación por umbral.
        model_context: Contexto del modelo.

    Returns:
        DataFrame con recomendaciones.
    """
    generated_at = datetime.now(timezone.utc).isoformat()
    recommendations: list[dict[str, Any]] = []

    def append_strategy(strategy_name: str, selected: pd.Series, notes: str) -> None:
        recommendations.append(
            {
                "generated_at": generated_at,
                "model_version": model_context.model_version,
                "strategy_name": strategy_name,
                "threshold": float(selected["threshold"]),
                "precision_score": float(selected["precision_score"]),
                "recall_score": float(selected["recall_score"]),
                "f1_score": float(selected["f1_score"]),
                "fbeta_score": float(selected["fbeta_score"]),
                "true_positives": int(selected["true_positives"]),
                "false_positives": int(selected["false_positives"]),
                "false_negatives": int(selected["false_negatives"]),
                "true_negatives": int(selected["true_negatives"]),
                "notes": notes,
            }
        )

    current_idx = (
        threshold_analysis["threshold"].sub(model_context.threshold).abs().idxmin()
    )
    append_strategy(
        "current_threshold",
        threshold_analysis.loc[current_idx],
        "Umbral vigente registrado en ml_model_metrics.",
    )

    f2_idx = threshold_analysis["fbeta_score"].idxmax()
    append_strategy(
        "max_f2",
        threshold_analysis.loc[f2_idx],
        "Recomendado para priorizar recall en operación logística.",
    )

    f1_idx = threshold_analysis["f1_score"].idxmax()
    append_strategy(
        "max_f1",
        threshold_analysis.loc[f1_idx],
        "Equilibrio matemático entre precision y recall.",
    )

    for floor in [0.10, 0.15, 0.20]:
        candidates = threshold_analysis[threshold_analysis["precision_score"] >= floor]

        if candidates.empty:
            continue

        best_idx = candidates["recall_score"].idxmax()
        append_strategy(
            f"precision_floor_{int(floor * 100)}",
            threshold_analysis.loc[best_idx],
            f"Máximo recall manteniendo precision >= {floor:.0%}.",
        )

    return pd.DataFrame(recommendations)


def persist_outputs(
    engine: Engine,
    risk_band_analysis: pd.DataFrame,
    threshold_analysis: pd.DataFrame,
    topk_analysis: pd.DataFrame,
    recommendations: pd.DataFrame,
    summary: dict[str, Any],
    logger: logging.Logger,
) -> None:
    """
    Guarda reportes en CSV/JSON y en PostgreSQL.

    Args:
        engine: Engine SQLAlchemy activo.
        risk_band_analysis: Métricas por banda.
        threshold_analysis: Métricas por umbral.
        topk_analysis: Métricas Top-K.
        recommendations: Recomendaciones de umbral.
        summary: Resumen JSON.
        logger: Logger activo.

    Returns:
        None.
    """
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    risk_band_analysis.to_csv(RISK_BAND_CSV, index=False, encoding="utf-8")
    threshold_analysis.to_csv(THRESHOLD_CSV, index=False, encoding="utf-8")
    topk_analysis.to_csv(TOPK_CSV, index=False, encoding="utf-8")

    SUMMARY_JSON.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    logger.info("Reportes CSV/JSON generados en reports/.")

    try:
        risk_band_analysis.to_sql(
            RISK_BAND_TABLE,
            con=engine,
            if_exists="replace",
            index=False,
            method="multi",
            chunksize=1000,
        )
        threshold_analysis.to_sql(
            THRESHOLD_TABLE,
            con=engine,
            if_exists="replace",
            index=False,
            method="multi",
            chunksize=1000,
        )
        topk_analysis.to_sql(
            TOPK_TABLE,
            con=engine,
            if_exists="replace",
            index=False,
            method="multi",
            chunksize=1000,
        )
        recommendations.to_sql(
            RECOMMENDATION_TABLE,
            con=engine,
            if_exists="replace",
            index=False,
            method="multi",
            chunksize=1000,
        )
    except Exception as exc:
        raise RuntimeError(f"No se pudieron persistir diagnósticos en PostgreSQL: {exc}") from exc

    logger.info("Diagnósticos ML cargados en PostgreSQL.")


def build_summary(
    dataframe: pd.DataFrame,
    model_context: ModelContext,
    threshold_analysis: pd.DataFrame,
    recommendations: pd.DataFrame,
    topk_analysis: pd.DataFrame,
) -> dict[str, Any]:
    """
    Construye resumen ejecutivo del ajuste de errores.

    Args:
        dataframe: Dataset evaluado.
        model_context: Contexto del modelo.
        threshold_analysis: Métricas por umbral.
        recommendations: Recomendaciones.
        topk_analysis: Métricas Top-K.

    Returns:
        Diccionario serializable a JSON.
    """
    total_rows = int(len(dataframe))
    total_late = int(dataframe["late_delivery"].sum())
    baseline_rate = float(dataframe["late_delivery"].mean())

    max_f2_row = recommendations[recommendations["strategy_name"] == "max_f2"].iloc[0]
    current_row = recommendations[recommendations["strategy_name"] == "current_threshold"].iloc[0]

    top10 = topk_analysis[topk_analysis["top_percentage"] == 0.10]

    if top10.empty:
        top10_payload: dict[str, Any] = {}
    else:
        row = top10.iloc[0]
        top10_payload = {
            "top_n_orders": int(row["top_n_orders"]),
            "late_orders_in_top": int(row["late_orders_in_top"]),
            "precision_at_k": float(row["precision_at_k"]),
            "recall_at_k": float(row["recall_at_k"]),
            "lift_at_k": float(row["lift_at_k"]),
        }

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model_context": asdict(model_context),
        "total_rows": total_rows,
        "total_late": total_late,
        "baseline_late_rate": baseline_rate,
        "current_threshold": {
            "threshold": float(current_row["threshold"]),
            "precision": float(current_row["precision_score"]),
            "recall": float(current_row["recall_score"]),
            "f1": float(current_row["f1_score"]),
            "f2": float(current_row["fbeta_score"]),
            "false_positives": int(current_row["false_positives"]),
            "false_negatives": int(current_row["false_negatives"]),
        },
        "recommended_threshold_max_f2": {
            "threshold": float(max_f2_row["threshold"]),
            "precision": float(max_f2_row["precision_score"]),
            "recall": float(max_f2_row["recall_score"]),
            "f1": float(max_f2_row["f1_score"]),
            "f2": float(max_f2_row["fbeta_score"]),
            "false_positives": int(max_f2_row["false_positives"]),
            "false_negatives": int(max_f2_row["false_negatives"]),
        },
        "top10_analysis": top10_payload,
        "output_files": {
            "risk_band_csv": str(RISK_BAND_CSV),
            "threshold_csv": str(THRESHOLD_CSV),
            "topk_csv": str(TOPK_CSV),
            "summary_json": str(SUMMARY_JSON),
        },
        "postgres_tables": [
            RISK_BAND_TABLE,
            THRESHOLD_TABLE,
            TOPK_TABLE,
            RECOMMENDATION_TABLE,
        ],
    }


def print_report(
    summary: dict[str, Any],
    recommendations: pd.DataFrame,
    topk_analysis: pd.DataFrame,
) -> None:
    """
    Imprime reporte ejecutivo en consola.

    Args:
        summary: Resumen ejecutivo.
        recommendations: Tabla de recomendaciones.
        topk_analysis: Tabla Top-K.

    Returns:
        None.
    """
    print("\n" + "=" * 72)
    print("RETAILOPS BI - AJUSTE DE ERRORES ML")
    print("=" * 72)
    print(f"Modelo evaluado:             {summary['model_context']['model_version']}")
    print(f"Registros evaluados:         {summary['total_rows']}")
    print(f"Entregas tardías reales:     {summary['total_late']}")
    print(f"Tasa base tardía:            {summary['baseline_late_rate']:.4%}")

    print("\nUmbral actual:")
    current = summary["current_threshold"]
    print(f"- threshold:                 {current['threshold']:.4f}")
    print(f"- precision:                 {current['precision']:.4f}")
    print(f"- recall:                    {current['recall']:.4f}")
    print(f"- F1:                        {current['f1']:.4f}")
    print(f"- F2:                        {current['f2']:.4f}")
    print(f"- falsos positivos:          {current['false_positives']}")
    print(f"- falsos negativos:          {current['false_negatives']}")

    print("\nUmbral recomendado por F2:")
    recommended = summary["recommended_threshold_max_f2"]
    print(f"- threshold:                 {recommended['threshold']:.4f}")
    print(f"- precision:                 {recommended['precision']:.4f}")
    print(f"- recall:                    {recommended['recall']:.4f}")
    print(f"- F1:                        {recommended['f1']:.4f}")
    print(f"- F2:                        {recommended['f2']:.4f}")
    print(f"- falsos positivos:          {recommended['false_positives']}")
    print(f"- falsos negativos:          {recommended['false_negatives']}")

    print("\nRecomendaciones disponibles:")
    for _, row in recommendations.iterrows():
        print(
            f"- {row['strategy_name']:<20} "
            f"thr={row['threshold']:.4f} "
            f"precision={row['precision_score']:.4f} "
            f"recall={row['recall_score']:.4f} "
            f"F2={row['fbeta_score']:.4f}"
        )

    print("\nTop-K operativo:")
    for _, row in topk_analysis.iterrows():
        print(
            f"- Top {row['top_percentage']:.0%}: "
            f"orders={int(row['top_n_orders'])}, "
            f"precision={row['precision_at_k']:.4f}, "
            f"recall={row['recall_at_k']:.4f}, "
            f"lift={row['lift_at_k']:.2f}x"
        )

    print("\nArchivos generados:")
    for key, value in summary["output_files"].items():
        print(f"- {key:<18} {value}")

    print("\nTablas PostgreSQL actualizadas:")
    for table_name in summary["postgres_tables"]:
        print(f"- {table_name}")

    print("=" * 72)


def run_error_adjustment() -> dict[str, Any]:
    """
    Ejecuta el ajuste diagnóstico de errores ML.

    Returns:
        Resumen ejecutivo del ajuste.

    Raises:
        RuntimeError: Si alguna etapa falla.
    """
    logger = configure_logger()
    engine: Engine | None = None

    try:
        logger.info("Iniciando ajuste de errores ML.")
        database_url = get_database_url()
        engine = create_sqlalchemy_engine(database_url)

        model_context = get_latest_model_context(engine)
        logger.info("Modelo más reciente: %s", model_context.model_version)

        dataframe = load_scored_dataset(engine, model_context.model_version)
        logger.info("Dataset de evaluación cargado | filas=%d", len(dataframe))

        risk_band_analysis = analyze_risk_bands(dataframe, model_context)
        threshold_analysis = analyze_thresholds(dataframe, model_context)
        topk_analysis = analyze_topk(dataframe, model_context, TOPK_PERCENTAGES)
        recommendations = select_recommended_thresholds(threshold_analysis, model_context)

        summary = build_summary(
            dataframe=dataframe,
            model_context=model_context,
            threshold_analysis=threshold_analysis,
            recommendations=recommendations,
            topk_analysis=topk_analysis,
        )

        persist_outputs(
            engine=engine,
            risk_band_analysis=risk_band_analysis,
            threshold_analysis=threshold_analysis,
            topk_analysis=topk_analysis,
            recommendations=recommendations,
            summary=summary,
            logger=logger,
        )

        print_report(summary, recommendations, topk_analysis)
        logger.info("Ajuste de errores ML finalizado correctamente.")

        return summary

    except Exception as exc:
        logger.exception("Ajuste de errores ML falló: %s", exc)
        raise RuntimeError(f"No se pudo completar el ajuste de errores ML: {exc}") from exc
    finally:
        if engine is not None:
            engine.dispose()
            logger.info("Engine SQLAlchemy cerrado.")


def main() -> None:
    """
    Punto de entrada del script.
    """
    try:
        run_error_adjustment()
    except Exception as exc:
        print("\nERROR: No se pudo completar el ajuste de errores ML.")
        print(f"Detalle: {exc}")
        print(f"Revisa el log: {LOG_FILE}")


if __name__ == "__main__":
    main()
