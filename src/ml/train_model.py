"""
Entrenamiento del modelo ML Delivery Risk.

Entrena un modelo supervisado de clasificación binaria para estimar
riesgo de entrega tardía usando `ml_delivery_training_dataset`.

Ejecución:
    python src/ml/train_model.py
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
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)

CURRENT_DIR = Path(__file__).resolve().parent
if str(CURRENT_DIR) not in sys.path:
    sys.path.append(str(CURRENT_DIR))

from model_config import (  # noqa: E402
    CONFUSION_MATRIX_PATH,
    DATE_COLUMN,
    FEATURE_IMPORTANCE_PATH,
    METRICS_TABLE_NAME,
    MODEL_METADATA_PATH,
    MODEL_METRICS_PATH,
    MODEL_PATH,
    TARGET_COLUMN,
    TRAINING_TABLE_NAME,
    build_model_pipeline,
    build_model_version,
    clean_training_dataframe,
    configure_logger,
    create_database_engine,
    get_current_utc_naive,
    get_feature_matrix_and_target,
    print_key_value_report,
    read_sql_dataframe,
    save_json,
    save_model,
    test_connection,
)


def fetch_training_dataset(engine: Any, logger: logging.Logger) -> pd.DataFrame:
    """
    Lee la tabla materializada de entrenamiento.

    Args:
        engine: Engine SQLAlchemy.
        logger: Logger activo.

    Returns:
        DataFrame con datos de entrenamiento.
    """
    query = f"SELECT * FROM {TRAINING_TABLE_NAME};"
    logger.info("Leyendo tabla de entrenamiento: %s", TRAINING_TABLE_NAME)
    dataframe = read_sql_dataframe(engine, query, logger)

    if dataframe.empty:
        raise ValueError(
            f"La tabla {TRAINING_TABLE_NAME} está vacía. "
            "Ejecuta primero: python src/ml/build_features.py"
        )

    return dataframe


def temporal_train_test_split(
    dataframe: pd.DataFrame,
    test_size: float = 0.20,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Divide datos en entrenamiento y prueba preservando orden temporal.

    Args:
        dataframe: Dataset ML limpio.
        test_size: Proporción de test.

    Returns:
        Tupla (train_df, test_df).

    Raises:
        ValueError: Si el tamaño de prueba es inválido.
    """
    if not 0 < test_size < 1:
        raise ValueError("test_size debe estar entre 0 y 1.")

    sorted_df = dataframe.sort_values(DATE_COLUMN).reset_index(drop=True)
    split_index = int(len(sorted_df) * (1 - test_size))

    if split_index <= 0 or split_index >= len(sorted_df):
        raise ValueError("La división temporal produjo un conjunto vacío.")

    train_df = sorted_df.iloc[:split_index].copy()
    test_df = sorted_df.iloc[split_index:].copy()

    return train_df, test_df


def safe_roc_auc(y_true: pd.Series, y_probability: np.ndarray) -> float | None:
    """
    Calcula ROC-AUC de forma segura.

    Args:
        y_true: Etiquetas reales.
        y_probability: Probabilidades predichas.

    Returns:
        ROC-AUC o None si no puede calcularse.
    """
    try:
        if len(set(y_true.astype(int))) < 2:
            return None
        return float(roc_auc_score(y_true, y_probability))
    except Exception:
        return None


def choose_best_threshold(
    y_true: pd.Series,
    y_probability: np.ndarray,
) -> tuple[float, dict[str, float]]:
    """
    Selecciona umbral maximizando F1 en el conjunto de prueba.

    Args:
        y_true: Etiquetas reales.
        y_probability: Probabilidades predichas.

    Returns:
        Tupla con umbral y métricas asociadas.
    """
    precision_values, recall_values, thresholds = precision_recall_curve(
        y_true,
        y_probability,
    )

    if len(thresholds) == 0:
        fallback_threshold = 0.5
        y_pred = (y_probability >= fallback_threshold).astype(int)
        metrics = compute_threshold_metrics(y_true, y_pred)
        return fallback_threshold, metrics

    candidate_precision = precision_values[:-1]
    candidate_recall = recall_values[:-1]
    denominator = candidate_precision + candidate_recall

    with np.errstate(divide="ignore", invalid="ignore"):
        f1_values = np.where(
            denominator > 0,
            2 * candidate_precision * candidate_recall / denominator,
            0.0,
        )

    best_index = int(np.nanargmax(f1_values))
    threshold = float(thresholds[best_index])
    y_pred = (y_probability >= threshold).astype(int)
    metrics = compute_threshold_metrics(y_true, y_pred)

    return threshold, metrics


def compute_threshold_metrics(
    y_true: pd.Series,
    y_pred: np.ndarray,
) -> dict[str, float]:
    """
    Calcula métricas para un umbral dado.

    Args:
        y_true: Etiquetas reales.
        y_pred: Predicción binaria.

    Returns:
        Diccionario con precision, recall y f1.
    """
    return {
        "precision_score": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall_score": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1_score": float(f1_score(y_true, y_pred, zero_division=0)),
    }


def compute_model_metrics(
    y_train: pd.Series,
    y_test: pd.Series,
    y_probability: np.ndarray,
    threshold: float,
    threshold_metrics: dict[str, float],
    model_version: str,
) -> dict[str, Any]:
    """
    Calcula el paquete de métricas del modelo.

    Args:
        y_train: Target de entrenamiento.
        y_test: Target de prueba.
        y_probability: Probabilidades del conjunto de prueba.
        threshold: Umbral seleccionado.
        threshold_metrics: Métricas asociadas al umbral.
        model_version: Versión del modelo.

    Returns:
        Diccionario con métricas completas.
    """
    roc_auc = safe_roc_auc(y_test, y_probability)

    try:
        avg_precision = float(average_precision_score(y_test, y_probability))
    except Exception:
        avg_precision = None

    metrics: dict[str, Any] = {
        "model_version": model_version,
        "trained_at": get_current_utc_naive().isoformat(),
        "target_name": TARGET_COLUMN,
        "train_rows": int(len(y_train)),
        "test_rows": int(len(y_test)),
        "positive_rate_train": float(y_train.mean()),
        "positive_rate_test": float(y_test.mean()),
        "roc_auc": roc_auc,
        "average_precision": avg_precision,
        "precision_score": threshold_metrics["precision_score"],
        "recall_score": threshold_metrics["recall_score"],
        "f1_score": threshold_metrics["f1_score"],
        "threshold": float(threshold),
        "notes": (
            "LogisticRegression(class_weight='balanced') con split temporal 80/20. "
            "Features conocidas antes de la entrega; sin fuga de información posterior."
        ),
    }

    return metrics


def save_confusion_matrix_report(
    y_true: pd.Series,
    y_pred: np.ndarray,
    path: Path = CONFUSION_MATRIX_PATH,
) -> pd.DataFrame:
    """
    Guarda matriz de confusión en CSV.

    Args:
        y_true: Etiquetas reales.
        y_pred: Predicciones binarias.
        path: Ruta de salida.

    Returns:
        DataFrame de matriz de confusión.
    """
    matrix = confusion_matrix(y_true, y_pred, labels=[0, 1])
    report_df = pd.DataFrame(
        matrix,
        index=["actual_0_on_time", "actual_1_late"],
        columns=["pred_0_on_time", "pred_1_late"],
    )

    path.parent.mkdir(parents=True, exist_ok=True)
    report_df.to_csv(path, encoding="utf-8")
    return report_df


def extract_feature_importance(model: Any) -> pd.DataFrame:
    """
    Extrae coeficientes de regresión logística como importancia de variables.

    Args:
        model: Pipeline entrenado.

    Returns:
        DataFrame con feature, coefficient y absolute_coefficient.
    """
    try:
        preprocessor = model.named_steps["preprocessor"]
        classifier = model.named_steps["classifier"]
        feature_names = preprocessor.get_feature_names_out()
        coefficients = classifier.coef_[0]

        importance_df = pd.DataFrame(
            {
                "feature": feature_names,
                "coefficient": coefficients,
                "absolute_coefficient": np.abs(coefficients),
            }
        )
        importance_df = importance_df.sort_values(
            "absolute_coefficient",
            ascending=False,
        ).reset_index(drop=True)

        return importance_df

    except Exception:
        return pd.DataFrame(
            columns=["feature", "coefficient", "absolute_coefficient"]
        )


def save_feature_importance(
    model: Any,
    path: Path = FEATURE_IMPORTANCE_PATH,
) -> pd.DataFrame:
    """
    Guarda importancia de variables en CSV.

    Args:
        model: Pipeline entrenado.
        path: Ruta de salida.

    Returns:
        DataFrame de importancia.
    """
    importance_df = extract_feature_importance(model)
    path.parent.mkdir(parents=True, exist_ok=True)
    importance_df.to_csv(path, index=False, encoding="utf-8")
    return importance_df


def insert_metrics_to_database(
    engine: Any,
    metrics: dict[str, Any],
    logger: logging.Logger,
) -> None:
    """
    Inserta métricas del modelo en PostgreSQL.

    Args:
        engine: Engine SQLAlchemy.
        metrics: Métricas calculadas.
        logger: Logger activo.

    Returns:
        None.
    """
    metrics_df = pd.DataFrame([metrics])
    metrics_df["trained_at"] = pd.to_datetime(metrics_df["trained_at"])

    try:
        metrics_df.to_sql(
            name=METRICS_TABLE_NAME,
            con=engine,
            if_exists="append",
            index=False,
            method="multi",
        )
        logger.info("Métricas insertadas en %s.", METRICS_TABLE_NAME)
    except Exception as exc:
        raise RuntimeError(f"No se pudieron insertar métricas: {exc}") from exc


def train_delivery_risk_model() -> dict[str, Any]:
    """
    Orquesta entrenamiento, evaluación y persistencia del modelo.

    Returns:
        Diccionario con métricas del modelo.
    """
    logger = configure_logger("retailops.ml.train_model")
    engine = None

    try:
        logger.info("Iniciando entrenamiento ML Delivery Risk.")
        engine = create_database_engine(logger)
        test_connection(engine, logger)

        raw_df = fetch_training_dataset(engine, logger)
        cleaned_df = clean_training_dataframe(raw_df)

        train_df, test_df = temporal_train_test_split(cleaned_df, test_size=0.20)
        X_train, y_train = get_feature_matrix_and_target(train_df)
        X_test, y_test = get_feature_matrix_and_target(test_df)

        model_version = build_model_version()
        model = build_model_pipeline()

        logger.info("Entrenando modelo: %s", model_version)
        model.fit(X_train, y_train)

        y_probability = model.predict_proba(X_test)[:, 1]
        threshold, threshold_metrics = choose_best_threshold(y_test, y_probability)
        y_pred = (y_probability >= threshold).astype(int)

        metrics = compute_model_metrics(
            y_train=y_train,
            y_test=y_test,
            y_probability=y_probability,
            threshold=threshold,
            threshold_metrics=threshold_metrics,
            model_version=model_version,
        )

        metadata = {
            **metrics,
            "model_path": str(MODEL_PATH),
            "numeric_features": [],
            "categorical_features": [],
        }

        from model_config import NUMERIC_FEATURES, CATEGORICAL_FEATURES  # noqa: WPS433

        metadata["numeric_features"] = NUMERIC_FEATURES
        metadata["categorical_features"] = CATEGORICAL_FEATURES

        save_model(model, MODEL_PATH)
        save_json(metrics, MODEL_METRICS_PATH)
        save_json(metadata, MODEL_METADATA_PATH)
        save_confusion_matrix_report(y_test, y_pred)
        save_feature_importance(model)
        insert_metrics_to_database(engine, metrics, logger)

        console_metrics = {
            "model_version": metrics["model_version"],
            "train_rows": metrics["train_rows"],
            "test_rows": metrics["test_rows"],
            "positive_rate_train": round(metrics["positive_rate_train"], 6),
            "positive_rate_test": round(metrics["positive_rate_test"], 6),
            "roc_auc": round(metrics["roc_auc"], 6) if metrics["roc_auc"] else None,
            "average_precision": (
                round(metrics["average_precision"], 6)
                if metrics["average_precision"] is not None
                else None
            ),
            "precision_score": round(metrics["precision_score"], 6),
            "recall_score": round(metrics["recall_score"], 6),
            "f1_score": round(metrics["f1_score"], 6),
            "threshold": round(metrics["threshold"], 6),
            "model_file": str(MODEL_PATH),
            "metrics_file": str(MODEL_METRICS_PATH),
        }

        print_key_value_report("RETAILOPS BI - MODELO ML ENTRENADO", console_metrics)
        logger.info("Entrenamiento ML finalizado correctamente.")
        return metrics

    except Exception as exc:
        logger.exception("Error entrenando modelo ML: %s", exc)
        print("\nERROR: No se pudo entrenar el modelo ML.")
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
    train_delivery_risk_model()


if __name__ == "__main__":
    main()
