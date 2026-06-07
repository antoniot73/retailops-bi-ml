"""
Configuración y utilidades compartidas para la fase ML Delivery Risk.

El módulo centraliza columnas, rutas, validaciones, conexión a PostgreSQL,
serialización de artefactos y construcción del pipeline de scikit-learn.

Cumple programación estructurada:
- funciones modulares;
- secuencia explícita;
- selección mediante if/elif/else;
- iteración cuando aplica;
- manejo de excepciones;
- logging;
- docstrings;
- type annotations.
"""

from __future__ import annotations

import inspect
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Final

import joblib
import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


SRC_DIR: Final[Path] = Path(__file__).resolve().parents[1]
PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parents[2]

if str(SRC_DIR) not in sys.path:
    sys.path.append(str(SRC_DIR))

from config import get_database_url  # noqa: E402


MODELS_DIR: Final[Path] = PROJECT_ROOT / "models"
REPORTS_DIR: Final[Path] = PROJECT_ROOT / "reports"
LOGS_DIR: Final[Path] = PROJECT_ROOT / "logs"

MODEL_PATH: Final[Path] = MODELS_DIR / "late_delivery_model.joblib"
MODEL_METADATA_PATH: Final[Path] = MODELS_DIR / "model_metadata.json"

MODEL_METRICS_PATH: Final[Path] = REPORTS_DIR / "model_metrics.json"
CONFUSION_MATRIX_PATH: Final[Path] = REPORTS_DIR / "confusion_matrix.csv"
FEATURE_IMPORTANCE_PATH: Final[Path] = REPORTS_DIR / "feature_importance.csv"
FEATURE_BUILD_REPORT_PATH: Final[Path] = REPORTS_DIR / "ml_feature_build_report.json"

ML_LOG_PATH: Final[Path] = LOGS_DIR / "ml_pipeline.log"

TARGET_COLUMN: Final[str] = "late_delivery"
ID_COLUMN: Final[str] = "order_id"
DATE_COLUMN: Final[str] = "purchase_timestamp"

TRAINING_VIEW_NAME: Final[str] = "vw_ml_training_dataset"
TRAINING_TABLE_NAME: Final[str] = "ml_delivery_training_dataset"
METRICS_TABLE_NAME: Final[str] = "ml_model_metrics"
SCORES_TABLE_NAME: Final[str] = "ml_delivery_risk_scores"

NUMERIC_FEATURES: Final[list[str]] = [
    "total_price",
    "total_freight",
    "freight_ratio",
    "item_count",
    "product_count",
    "seller_count",
    "product_weight_g_mean",
    "product_volume_cm3_mean",
    "payment_total",
    "max_installments",
    "payment_rows",
    "estimated_days",
    "shipping_limit_days",
    "purchase_month",
    "purchase_dayofweek",
    "purchase_hour",
    "purchase_quarter",
]

CATEGORICAL_FEATURES: Final[list[str]] = [
    "customer_state",
    "seller_state",
    "main_category",
    "main_payment_type",
]

REQUIRED_COLUMNS: Final[list[str]] = [
    ID_COLUMN,
    DATE_COLUMN,
    TARGET_COLUMN,
    *NUMERIC_FEATURES,
    *CATEGORICAL_FEATURES,
]


def ensure_ml_directories() -> None:
    """
    Crea los directorios necesarios para artefactos, reportes y logs.

    Returns:
        None.
    """
    for directory in [MODELS_DIR, REPORTS_DIR, LOGS_DIR]:
        directory.mkdir(parents=True, exist_ok=True)


def configure_logger(name: str = "retailops.ml") -> logging.Logger:
    """
    Configura logging en consola y archivo para scripts ML.

    Args:
        name: Nombre lógico del logger.

    Returns:
        Logger configurado.
    """
    ensure_ml_directories()
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    stream_handler = logging.StreamHandler()
    stream_handler.setFormatter(formatter)
    logger.addHandler(stream_handler)

    file_handler = logging.FileHandler(ML_LOG_PATH, encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


def get_current_utc_naive() -> datetime:
    """
    Obtiene timestamp UTC sin zona horaria para PostgreSQL TIMESTAMP.

    Returns:
        Datetime UTC sin tzinfo.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)


def build_model_version(prefix: str = "late_delivery_logreg") -> str:
    """
    Construye un identificador reproducible de versión de modelo.

    Args:
        prefix: Prefijo descriptivo del modelo.

    Returns:
        Versión textual del modelo.
    """
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return f"{prefix}_{timestamp}"


def create_database_engine(logger: logging.Logger) -> Engine:
    """
    Crea un engine SQLAlchemy usando DATABASE_URL.

    Args:
        logger: Logger activo.

    Returns:
        Engine SQLAlchemy.

    Raises:
        RuntimeError: Si la conexión no puede crearse.
    """
    try:
        database_url = get_database_url()
        engine = create_engine(database_url, pool_pre_ping=True)
        logger.info("Engine SQLAlchemy creado para fase ML.")
        return engine
    except Exception as exc:
        raise RuntimeError(f"No se pudo crear engine PostgreSQL: {exc}") from exc


def test_connection(engine: Engine, logger: logging.Logger) -> None:
    """
    Verifica conexión a PostgreSQL.

    Args:
        engine: Engine SQLAlchemy.
        logger: Logger activo.

    Returns:
        None.

    Raises:
        RuntimeError: Si la conexión falla.
    """
    try:
        with engine.connect() as connection:
            version = connection.execute(text("SELECT version();")).scalar()
        logger.info("Conexión PostgreSQL verificada para ML: %s", version)
    except Exception as exc:
        raise RuntimeError(f"No se pudo verificar PostgreSQL: {exc}") from exc


def read_sql_dataframe(engine: Engine, query: str, logger: logging.Logger) -> pd.DataFrame:
    """
    Ejecuta una consulta SQL y devuelve un DataFrame.

    Args:
        engine: Engine SQLAlchemy.
        query: Consulta SQL.
        logger: Logger activo.

    Returns:
        DataFrame resultante.

    Raises:
        RuntimeError: Si la consulta falla.
    """
    try:
        dataframe = pd.read_sql_query(sql=text(query), con=engine)
        logger.info("Consulta ejecutada correctamente | filas=%d", len(dataframe))
        return dataframe
    except Exception as exc:
        raise RuntimeError(f"Error ejecutando consulta SQL: {exc}") from exc


def truncate_table(engine: Engine, table_name: str, logger: logging.Logger) -> None:
    """
    Trunca una tabla PostgreSQL.

    Args:
        engine: Engine SQLAlchemy.
        table_name: Nombre de la tabla.

    Returns:
        None.

    Raises:
        RuntimeError: Si TRUNCATE falla.
    """
    try:
        with engine.begin() as connection:
            connection.execute(text(f"TRUNCATE TABLE {table_name};"))
        logger.info("Tabla truncada: %s", table_name)
    except Exception as exc:
        raise RuntimeError(f"No se pudo truncar {table_name}: {exc}") from exc


def append_dataframe_to_table(
    engine: Engine,
    dataframe: pd.DataFrame,
    table_name: str,
    logger: logging.Logger,
    chunksize: int = 1000,
) -> int:
    """
    Inserta un DataFrame en una tabla existente.

    Args:
        engine: Engine SQLAlchemy.
        dataframe: Datos a insertar.
        table_name: Tabla destino.
        logger: Logger activo.
        chunksize: Tamaño de lotes de inserción.

    Returns:
        Número de filas insertadas.

    Raises:
        RuntimeError: Si la inserción falla.
    """
    if dataframe.empty:
        logger.warning("DataFrame vacío; no se insertan filas en %s.", table_name)
        return 0

    try:
        dataframe.to_sql(
            name=table_name,
            con=engine,
            if_exists="append",
            index=False,
            method="multi",
            chunksize=chunksize,
        )
        logger.info("DataFrame insertado en %s | filas=%d", table_name, len(dataframe))
        return int(len(dataframe))
    except Exception as exc:
        raise RuntimeError(f"No se pudo insertar en {table_name}: {exc}") from exc


def validate_required_columns(dataframe: pd.DataFrame, columns: list[str]) -> None:
    """
    Verifica que un DataFrame tenga columnas requeridas.

    Args:
        dataframe: DataFrame a validar.
        columns: Columnas esperadas.

    Returns:
        None.

    Raises:
        ValueError: Si faltan columnas.
    """
    missing_columns: list[str] = []

    for column in columns:
        if column not in dataframe.columns:
            missing_columns.append(column)

    if missing_columns:
        raise ValueError(f"Faltan columnas requeridas: {missing_columns}")


def clean_training_dataframe(dataframe: pd.DataFrame) -> pd.DataFrame:
    """
    Limpia y normaliza la base de entrenamiento.

    Args:
        dataframe: Datos provenientes de la vista o tabla ML.

    Returns:
        DataFrame limpio y ordenado.

    Raises:
        ValueError: Si el dataset queda vacío.
    """
    validate_required_columns(dataframe, REQUIRED_COLUMNS)
    cleaned = dataframe.copy()

    cleaned[DATE_COLUMN] = pd.to_datetime(cleaned[DATE_COLUMN], errors="coerce")
    cleaned[TARGET_COLUMN] = pd.to_numeric(cleaned[TARGET_COLUMN], errors="coerce")

    for column in NUMERIC_FEATURES:
        cleaned[column] = pd.to_numeric(cleaned[column], errors="coerce")

    for column in CATEGORICAL_FEATURES:
        cleaned[column] = cleaned[column].fillna("unknown").astype(str).str.strip()
        cleaned.loc[cleaned[column] == "", column] = "unknown"

    cleaned = cleaned.dropna(subset=[ID_COLUMN, DATE_COLUMN, TARGET_COLUMN])
    cleaned[TARGET_COLUMN] = cleaned[TARGET_COLUMN].astype(int)

    valid_target_mask = cleaned[TARGET_COLUMN].isin([0, 1])
    cleaned = cleaned.loc[valid_target_mask].copy()

    cleaned = cleaned.drop_duplicates(subset=[ID_COLUMN], keep="first")
    cleaned = cleaned.sort_values(DATE_COLUMN).reset_index(drop=True)

    if cleaned.empty:
        raise ValueError("El dataset ML quedó vacío después de limpieza.")

    return cleaned


def build_preprocessor() -> ColumnTransformer:
    """
    Construye el preprocesador de features.

    Returns:
        ColumnTransformer con imputación, escalado y one-hot encoding.
    """
    numeric_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )

    encoder_kwargs: dict[str, Any] = {"handle_unknown": "ignore"}
    encoder_signature = inspect.signature(OneHotEncoder)

    if "sparse_output" in encoder_signature.parameters:
        encoder_kwargs["sparse_output"] = True
    elif "sparse" in encoder_signature.parameters:
        encoder_kwargs["sparse"] = True

    categorical_pipeline = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(**encoder_kwargs)),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("numeric", numeric_pipeline, NUMERIC_FEATURES),
            ("categorical", categorical_pipeline, CATEGORICAL_FEATURES),
        ],
        remainder="drop",
    )


def build_model_pipeline() -> Pipeline:
    """
    Construye el pipeline completo de entrenamiento.

    Returns:
        Pipeline de scikit-learn con preprocesamiento y regresión logística.
    """
    model = LogisticRegression(
        max_iter=1500,
        class_weight="balanced",
        solver="lbfgs",
    )

    return Pipeline(
        steps=[
            ("preprocessor", build_preprocessor()),
            ("classifier", model),
        ]
    )


def save_json(data: dict[str, Any], path: Path) -> None:
    """
    Guarda un diccionario como JSON.

    Args:
        data: Datos serializables.
        path: Ruta de salida.

    Returns:
        None.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )


def load_json(path: Path) -> dict[str, Any]:
    """
    Lee un JSON como diccionario.

    Args:
        path: Ruta del archivo.

    Returns:
        Diccionario leído.

    Raises:
        FileNotFoundError: Si el archivo no existe.
    """
    if not path.exists():
        raise FileNotFoundError(f"No existe el archivo JSON: {path}")

    return json.loads(path.read_text(encoding="utf-8"))


def save_model(model: Pipeline, path: Path = MODEL_PATH) -> None:
    """
    Guarda un modelo scikit-learn en disco.

    Args:
        model: Pipeline entrenado.
        path: Ruta del archivo joblib.

    Returns:
        None.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)


def load_model(path: Path = MODEL_PATH) -> Pipeline:
    """
    Carga un modelo scikit-learn desde disco.

    Args:
        path: Ruta del archivo joblib.

    Returns:
        Pipeline cargado.

    Raises:
        FileNotFoundError: Si el modelo no existe.
    """
    if not path.exists():
        raise FileNotFoundError(f"No existe el modelo entrenado: {path}")

    return joblib.load(path)


def get_feature_matrix_and_target(dataframe: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """
    Separa features y target.

    Args:
        dataframe: Dataset limpio.

    Returns:
        Tupla (X, y).
    """
    feature_columns = [*NUMERIC_FEATURES, *CATEGORICAL_FEATURES]
    X = dataframe[feature_columns].copy()
    y = dataframe[TARGET_COLUMN].astype(int).copy()
    return X, y


def print_key_value_report(title: str, values: dict[str, Any]) -> None:
    """
    Imprime un reporte tabular sencillo en consola.

    Args:
        title: Título del reporte.
        values: Pares clave-valor.

    Returns:
        None.
    """
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)

    if not values:
        print("Sin valores para reportar.")
    else:
        for key, value in values.items():
            print(f"{key:<35} {value}")

    print("=" * 72)
