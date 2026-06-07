"""
Evaluación del modelo ML Delivery Risk.

Este script recarga el modelo entrenado, reproduce la separación temporal
y genera reportes de evaluación en consola y archivos.

Ejecución:
    python src/ml/evaluate_model.py
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.append(str(CURRENT_DIR))

from model_config import (  # noqa: E402
    MODEL_METADATA_PATH,
    TARGET_COLUMN,
    TRAINING_TABLE_NAME,
    clean_training_dataframe,
    configure_logger,
    create_database_engine,
    get_feature_matrix_and_target,
    load_json,
    load_model,
    print_key_value_report,
    read_sql_dataframe,
    test_connection,
)
from train_model import temporal_train_test_split  # noqa: E402


def fetch_dataset(engine: Any, logger: logging.Logger) -> pd.DataFrame:
    """
    Lee la tabla de entrenamiento materializada.

    Args:
        engine: Engine SQLAlchemy.
        logger: Logger activo.

    Returns:
        DataFrame con datos de entrenamiento.
    """
    query = f"SELECT * FROM {TRAINING_TABLE_NAME};"
    return read_sql_dataframe(engine, query, logger)


def compute_evaluation_report(
    y_true: pd.Series,
    y_probability: np.ndarray,
    threshold: float,
) -> dict[str, Any]:
    """
    Calcula métricas de evaluación.

    Args:
        y_true: Etiquetas reales.
        y_probability: Probabilidades predichas.
        threshold: Umbral de clasificación.

    Returns:
        Diccionario de métricas.
    """
    y_pred = (y_probability >= threshold).astype(int)
    report: dict[str, Any] = {
        "rows": int(len(y_true)),
        "positive_rate": float(y_true.mean()),
        "threshold": float(threshold),
        "precision_score": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall_score": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1_score": float(f1_score(y_true, y_pred, zero_division=0)),
        "average_precision": float(average_precision_score(y_true, y_probability)),
    }

    if len(set(y_true.astype(int))) >= 2:
        report["roc_auc"] = float(roc_auc_score(y_true, y_probability))
    else:
        report["roc_auc"] = None

    return report


def run_evaluation() -> dict[str, Any]:
    """
    Orquesta evaluación del modelo guardado.

    Returns:
        Reporte de métricas.
    """
    logger = configure_logger("retailops.ml.evaluate_model")
    engine = None

    try:
        logger.info("Iniciando evaluación de modelo ML.")
        metadata = load_json(MODEL_METADATA_PATH)
        threshold = float(metadata.get("threshold", 0.5))

        model = load_model()
        engine = create_database_engine(logger)
        test_connection(engine, logger)

        raw_df = fetch_dataset(engine, logger)
        cleaned_df = clean_training_dataframe(raw_df)
        _, test_df = temporal_train_test_split(cleaned_df, test_size=0.20)
        X_test, y_test = get_feature_matrix_and_target(test_df)

        y_probability = model.predict_proba(X_test)[:, 1]
        report = compute_evaluation_report(y_test, y_probability, threshold)
        report["model_version"] = metadata.get("model_version", "unknown")

        print_key_value_report("RETAILOPS BI - EVALUACIÓN ML", report)
        logger.info("Evaluación ML finalizada correctamente.")
        return report

    except Exception as exc:
        logger.exception("Error evaluando modelo ML: %s", exc)
        print("\nERROR: No se pudo evaluar el modelo ML.")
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
    run_evaluation()


if __name__ == "__main__":
    main()
