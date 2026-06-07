"""
Transformaciones del pipeline RetailOps BI.

Este módulo aplica normalización de columnas, tipos de datos, fechas y
tratamiento mínimo de valores faltantes sin alterar el significado original
de las tablas staging.
"""

from __future__ import annotations

import logging
from typing import Any

import pandas as pd

try:
    from config import DATE_COLUMNS, INTEGER_COLUMNS, NUMERIC_COLUMNS
except ImportError:
    from .config import DATE_COLUMNS, INTEGER_COLUMNS, NUMERIC_COLUMNS


def normalize_column_names(dataframe: pd.DataFrame) -> pd.DataFrame:
    """
    Normaliza nombres de columnas a minúsculas sin espacios laterales.

    Args:
        dataframe: DataFrame de entrada.

    Returns:
        DataFrame con nombres de columnas normalizados.
    """
    output = dataframe.copy()
    output.columns = [str(column).strip().lower() for column in output.columns]
    return output


def strip_text_columns(dataframe: pd.DataFrame) -> pd.DataFrame:
    """
    Limpia espacios laterales en columnas de texto.

    Args:
        dataframe: DataFrame de entrada.

    Returns:
        DataFrame con columnas tipo object normalizadas.
    """
    output = dataframe.copy()

    for column in output.select_dtypes(include=["object"]).columns:
        output[column] = output[column].where(output[column].isna(), output[column].astype(str).str.strip())
        output[column] = output[column].replace({"": pd.NA})

    return output


def convert_date_columns(
    dataframe: pd.DataFrame,
    date_columns: list[str],
    table_key: str,
    logger: logging.Logger,
) -> pd.DataFrame:
    """
    Convierte columnas de fecha a datetime.

    Args:
        dataframe: DataFrame de entrada.
        date_columns: Columnas que deben convertirse.
        table_key: Nombre lógico de la tabla.
        logger: Logger del proyecto.

    Returns:
        DataFrame con fechas convertidas.
    """
    output = dataframe.copy()

    for column in date_columns:
        if column in output.columns:
            output[column] = pd.to_datetime(output[column], errors="coerce")
            logger.debug("Columna datetime convertida: %s.%s", table_key, column)
        else:
            logger.warning("No existe columna de fecha esperada: %s.%s", table_key, column)

    return output


def convert_numeric_columns(
    dataframe: pd.DataFrame,
    numeric_columns: list[str],
    table_key: str,
    logger: logging.Logger,
) -> pd.DataFrame:
    """
    Convierte columnas numéricas a valores numéricos compatibles con SQL.

    Args:
        dataframe: DataFrame de entrada.
        numeric_columns: Columnas numéricas esperadas.
        table_key: Nombre lógico de la tabla.
        logger: Logger del proyecto.

    Returns:
        DataFrame con columnas numéricas convertidas.
    """
    output = dataframe.copy()

    for column in numeric_columns:
        if column in output.columns:
            output[column] = pd.to_numeric(output[column], errors="coerce")
            logger.debug("Columna numérica convertida: %s.%s", table_key, column)
        else:
            logger.warning("No existe columna numérica esperada: %s.%s", table_key, column)

    return output


def convert_integer_columns(
    dataframe: pd.DataFrame,
    integer_columns: list[str],
    table_key: str,
    logger: logging.Logger,
) -> pd.DataFrame:
    """
    Convierte columnas enteras usando dtype nullable Int64.

    Args:
        dataframe: DataFrame de entrada.
        integer_columns: Columnas enteras esperadas.
        table_key: Nombre lógico de la tabla.
        logger: Logger del proyecto.

    Returns:
        DataFrame con columnas enteras convertidas.
    """
    output = dataframe.copy()

    for column in integer_columns:
        if column in output.columns:
            output[column] = pd.to_numeric(output[column], errors="coerce").astype("Int64")
            logger.debug("Columna entera convertida: %s.%s", table_key, column)
        else:
            logger.warning("No existe columna entera esperada: %s.%s", table_key, column)

    return output


def replace_nan_with_none(dataframe: pd.DataFrame) -> pd.DataFrame:
    """
    Reemplaza valores NaN/NaT por None antes de cargar a SQL.

    Args:
        dataframe: DataFrame de entrada.

    Returns:
        DataFrame con valores faltantes compatibles con SQL.
    """
    output = dataframe.copy()
    return output.where(pd.notnull(output), None)


def transform_table(
    table_key: str,
    dataframe: pd.DataFrame,
    logger: logging.Logger,
) -> pd.DataFrame:
    """
    Transforma una tabla específica del MVP.

    Args:
        table_key: Nombre lógico de tabla.
        dataframe: DataFrame original.
        logger: Logger del proyecto.

    Returns:
        DataFrame transformado y listo para staging.
    """
    logger.info("Transformando tabla: %s", table_key)

    output = normalize_column_names(dataframe)
    output = strip_text_columns(output)

    if table_key in DATE_COLUMNS:
        output = convert_date_columns(output, DATE_COLUMNS[table_key], table_key, logger)

    if table_key in NUMERIC_COLUMNS:
        output = convert_numeric_columns(output, NUMERIC_COLUMNS[table_key], table_key, logger)

    if table_key in INTEGER_COLUMNS:
        output = convert_integer_columns(output, INTEGER_COLUMNS[table_key], table_key, logger)

    output = replace_nan_with_none(output)

    logger.info(
        "Tabla transformada: %s | filas=%d | columnas=%d",
        table_key,
        len(output),
        len(output.columns),
    )
    return output


def transform_mvp_tables(
    tables: dict[str, pd.DataFrame],
    logger: logging.Logger,
) -> dict[str, pd.DataFrame]:
    """
    Transforma todas las tablas del MVP.

    Args:
        tables: Diccionario table_key -> DataFrame.
        logger: Logger del proyecto.

    Returns:
        Diccionario table_key -> DataFrame transformado.
    """
    transformed_tables: dict[str, pd.DataFrame] = {}

    for table_key, dataframe in tables.items():
        try:
            transformed_tables[table_key] = transform_table(table_key, dataframe, logger)
        except Exception as exc:
            logger.exception("Error transformando tabla %s", table_key)
            raise RuntimeError(f"Error transformando tabla {table_key}: {exc}") from exc

    return transformed_tables
