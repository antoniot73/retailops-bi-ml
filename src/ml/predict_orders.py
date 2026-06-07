"""
Generación de scores ML Delivery Risk.

Este script carga el modelo entrenado, predice probabilidad de entrega tardía
para todos los pedidos modelables y guarda los resultados en PostgreSQL.

Ejecución:
    python src/ml/predict_orders.py
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.append(str(CURRENT_DIR))

from model_config import (  # noqa: E402
    CATEGORICAL_FEATURES,
    DATE_COLUMN,
    ID_COLUMN,
    MODEL_METADATA_PATH,
    NUMERIC_FEATURES,
    SCORES_TABLE_NAME,
    TARGET_COLUMN,
    TRAINING_TABLE_NAME,
    append_dataframe_to_table,
    clean_training_dataframe,
    configure_logger,
    create_database_engine,
    get_current_utc_naive,
    get_feature_matrix_and_target,
    load_json,
    load_model,
    print_key_value_report,
    read_sql_dataframe,
    test_connection,
    truncate_table,
)


def fetch_scoring_dataset(engine: Any, logger: logging.Logger) -> pd.DataFrame:
    """
    Lee dataset de scoring desde la tabla materializada.

    Args:
        engine: Engine SQLAlchemy.
        logger: Logger activo.

    Returns:
        DataFrame con pedidos modelables.
    """
    query = f"SELECT * FROM {TRAINING_TABLE_NAME};"
    return read_sql_dataframe(engine, query, logger)


def assign_risk_bands(probabilities: np.ndarray) -> list[str]:
    """
    Asigna bandas de riesgo por percentiles.

    Args:
        probabilities: Probabilidades de entrega tardía.

    Returns:
        Lista de bandas: bajo, medio o alto.
    """
    if len(probabilities) == 0:
        return []

    q70 = float(np.quantile(probabilities, 0.70))
    q90 = float(np.quantile(probabilities, 0.90))

    bands: list[str] = []

    for probability in probabilities:
        if probability >= q90:
            bands.append("alto")
        elif probability >= q70:
            bands.append("medio")
        else:
            bands.append("bajo")

    return bands


def build_scores_dataframe(
    dataframe: pd.DataFrame,
    probabilities: np.ndarray,
    model_version: str,
) -> pd.DataFrame:
    """
    Construye el DataFrame de scores para PostgreSQL.

    Args:
        dataframe: Dataset ML limpio.
        probabilities: Probabilidades predichas.
        model_version: Versión del modelo.

    Returns:
        DataFrame compatible con ml_delivery_risk_scores.
    """
    prediction_timestamp = get_current_utc_naive()
    risk_bands = assign_risk_bands(probabilities)

    scores_df = pd.DataFrame(
        {
            "order_id": dataframe[ID_COLUMN].astype(str),
            "model_version": model_version,
            "prediction_timestamp": prediction_timestamp,
            "probability_late": probabilities,
            "risk_band": risk_bands,
            "customer_state": dataframe["customer_state"],
            "seller_state": dataframe["seller_state"],
            "main_category": dataframe["main_category"],
            "total_price": dataframe["total_price"],
            "total_freight": dataframe["total_freight"],
            "estimated_days": dataframe["estimated_days"],
        }
    )

    return scores_df


def summarize_scores(scores_df: pd.DataFrame) -> dict[str, Any]:
    """
    Resume scores generados.

    Args:
        scores_df: DataFrame de scores.

    Returns:
        Diccionario de resumen.
    """
    risk_counts = scores_df["risk_band"].value_counts().to_dict()
    summary: dict[str, Any] = {
        "scored_orders": int(len(scores_df)),
        "avg_probability_late": round(float(scores_df["probability_late"].mean()), 6),
        "min_probability_late": round(float(scores_df["probability_late"].min()), 6),
        "max_probability_late": round(float(scores_df["probability_late"].max()), 6),
        "low_risk_orders": int(risk_counts.get("bajo", 0)),
        "medium_risk_orders": int(risk_counts.get("medio", 0)),
        "high_risk_orders": int(risk_counts.get("alto", 0)),
    }
    return summary


def run_predictions() -> dict[str, Any]:
    """
    Orquesta scoring y carga de predicciones a PostgreSQL.

    Returns:
        Resumen de scores.
    """
    logger = configure_logger("retailops.ml.predict_orders")
    engine = None

    try:
        logger.info("Iniciando generación de scores ML.")
        metadata = load_json(MODEL_METADATA_PATH)
        model_version = str(metadata.get("model_version", "unknown"))
        model = load_model()

        engine = create_database_engine(logger)
        test_connection(engine, logger)

        raw_df = fetch_scoring_dataset(engine, logger)
        cleaned_df = clean_training_dataframe(raw_df)
        X, _ = get_feature_matrix_and_target(cleaned_df)

        probabilities = model.predict_proba(X)[:, 1]
        scores_df = build_scores_dataframe(cleaned_df, probabilities, model_version)

        truncate_table(engine, SCORES_TABLE_NAME, logger)
        inserted_rows = append_dataframe_to_table(
            engine=engine,
            dataframe=scores_df,
            table_name=SCORES_TABLE_NAME,
            logger=logger,
            chunksize=1000,
        )

        summary = summarize_scores(scores_df)
        summary["inserted_rows"] = inserted_rows
        summary["model_version"] = model_version

        print_key_value_report("RETAILOPS BI - SCORES ML CARGADOS", summary)
        logger.info("Scoring ML finalizado correctamente.")
        return summary

    except Exception as exc:
        logger.exception("Error generando scores ML: %s", exc)
        print("\nERROR: No se pudieron generar/cargar scores ML.")
        print(f"Detalle: {exc}")
        raise
    finally:
        if engine is not None:
            engine.dispose()
            logger.info("Engine SQLAlchemy cerrado.")


def main() -> None:
    """
    Punto de entrada.

    Returns:
        None.
    """
    run_predictions()


if __name__ == "__main__":
    main()
