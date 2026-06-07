"""
Orquestador de la fase ML Delivery Risk.

Ejecuta, en orden:
1. build_features
2. train_model
3. evaluate_model
4. predict_orders

Ejecución:
    python src/ml/run_ml_pipeline.py
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.append(str(CURRENT_DIR))

from build_features import run_feature_build  # noqa: E402
from evaluate_model import run_evaluation  # noqa: E402
from model_config import configure_logger, print_key_value_report  # noqa: E402
from predict_orders import run_predictions  # noqa: E402
from train_model import train_delivery_risk_model  # noqa: E402


def run_full_ml_pipeline() -> dict[str, Any]:
    """
    Ejecuta la fase ML completa de punta a punta.

    Returns:
        Diccionario con resultados principales de cada etapa.
    """
    logger = configure_logger("retailops.ml.run_ml_pipeline")
    results: dict[str, Any] = {}

    try:
        logger.info("Iniciando pipeline ML completo.")
        feature_summary = run_feature_build()
        training_metrics = train_delivery_risk_model()
        evaluation_report = run_evaluation()
        scoring_summary = run_predictions()

        results = {
            "feature_rows": feature_summary.get("rows"),
            "model_version": training_metrics.get("model_version"),
            "roc_auc": training_metrics.get("roc_auc"),
            "average_precision": training_metrics.get("average_precision"),
            "scored_orders": scoring_summary.get("scored_orders"),
            "high_risk_orders": scoring_summary.get("high_risk_orders"),
        }

        print_key_value_report("RETAILOPS BI - PIPELINE ML COMPLETO", results)
        logger.info("Pipeline ML completo finalizado correctamente.")
        return results

    except Exception as exc:
        logger.exception("Pipeline ML falló: %s", exc)
        print("\nERROR: El pipeline ML no pudo completarse.")
        print(f"Detalle: {exc}")
        raise


def main() -> None:
    """
    Punto de entrada.

    Returns:
        None.
    """
    run_full_ml_pipeline()


if __name__ == "__main__":
    main()
