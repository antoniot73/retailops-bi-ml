"""
Construcción de dataset ML para Delivery Risk.

Este script lee `vw_ml_training_dataset`, limpia la base modelable
y la materializa en `ml_delivery_training_dataset`.

Ejecución:
    python src/ml/build_features.py
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any

import pandas as pd

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.append(str(CURRENT_DIR))

from model_config import (  # noqa: E402
    FEATURE_BUILD_REPORT_PATH,
    TARGET_COLUMN,
    TRAINING_TABLE_NAME,
    TRAINING_VIEW_NAME,
    append_dataframe_to_table,
    clean_training_dataframe,
    configure_logger,
    create_database_engine,
    get_current_utc_naive,
    print_key_value_report,
    read_sql_dataframe,
    save_json,
    test_connection,
    truncate_table,
)


def fetch_training_view(engine: Any, logger: logging.Logger) -> pd.DataFrame:
    """
    Lee la vista base de entrenamiento desde PostgreSQL.

    Args:
        engine: Engine SQLAlchemy.
        logger: Logger activo.

    Returns:
        DataFrame con datos de la vista ML.
    """
    query = f"SELECT * FROM {TRAINING_VIEW_NAME};"
    logger.info("Leyendo vista de entrenamiento: %s", TRAINING_VIEW_NAME)
    return read_sql_dataframe(engine, query, logger)


def summarize_features(dataframe: pd.DataFrame) -> dict[str, Any]:
    """
    Resume el dataset modelable.

    Args:
        dataframe: Dataset ML limpio.

    Returns:
        Diccionario de métricas de resumen.
    """
    total_rows = int(len(dataframe))
    positive_rows = int(dataframe[TARGET_COLUMN].sum())
    negative_rows = int(total_rows - positive_rows)
    positive_rate = float(dataframe[TARGET_COLUMN].mean()) if total_rows > 0 else 0.0

    summary: dict[str, Any] = {
        "generated_at": get_current_utc_naive().isoformat(),
        "rows": total_rows,
        "columns": int(dataframe.shape[1]),
        "positive_rows": positive_rows,
        "negative_rows": negative_rows,
        "positive_rate": round(positive_rate, 6),
        "source_view": TRAINING_VIEW_NAME,
        "target_table": TRAINING_TABLE_NAME,
    }

    return summary


def materialize_training_dataset(
    engine: Any,
    dataframe: pd.DataFrame,
    logger: logging.Logger,
) -> int:
    """
    Carga el dataset limpio en la tabla materializada ML.

    Args:
        engine: Engine SQLAlchemy.
        dataframe: Dataset ML limpio.
        logger: Logger activo.

    Returns:
        Número de filas insertadas.
    """
    truncate_table(engine, TRAINING_TABLE_NAME, logger)
    inserted_rows = append_dataframe_to_table(
        engine=engine,
        dataframe=dataframe,
        table_name=TRAINING_TABLE_NAME,
        logger=logger,
        chunksize=1000,
    )
    return inserted_rows


def run_feature_build() -> dict[str, Any]:
    """
    Orquesta la construcción de features ML.

    Returns:
        Diccionario con métricas de ejecución.
    """
    logger = configure_logger("retailops.ml.build_features")
    engine = None

    try:
        logger.info("Iniciando construcción de features ML.")
        engine = create_database_engine(logger)
        test_connection(engine, logger)

        raw_df = fetch_training_view(engine, logger)
        cleaned_df = clean_training_dataframe(raw_df)
        inserted_rows = materialize_training_dataset(engine, cleaned_df, logger)

        summary = summarize_features(cleaned_df)
        summary["inserted_rows"] = inserted_rows

        save_json(summary, FEATURE_BUILD_REPORT_PATH)
        print_key_value_report("RETAILOPS BI - FEATURE BUILD ML FINALIZADO", summary)
        logger.info("Construcción de features ML finalizada correctamente.")
        return summary

    except Exception as exc:
        logger.exception("Error en construcción de features ML: %s", exc)
        print("\nERROR: No se pudo construir el dataset ML.")
        print(f"Detalle: {exc}")
        raise
    finally:
        if engine is not None:
            engine.dispose()
            logger.info("Engine SQLAlchemy cerrado.")


def main() -> None:
    """
    Punto de entrada del script.

    Returns:
        None.
    """
    run_feature_build()


if __name__ == "__main__":
    main()
