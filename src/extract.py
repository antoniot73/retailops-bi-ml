"""
Extracción de datos del ZIP Olist para RetailOps BI.

Este módulo lee los CSV del MVP desde archive.zip y devuelve DataFrames
en memoria para su transformación y carga posterior.
"""

from __future__ import annotations

import logging
import zipfile
from pathlib import Path

import pandas as pd

try:
    from config import MVP_FILES
except ImportError:
    from .config import MVP_FILES


def validate_archive_path(zip_path: Path) -> None:
    """
    Valida que el ZIP exista y pueda abrirse.

    Args:
        zip_path: Ruta del archivo archive.zip.

    Raises:
        FileNotFoundError: Si el ZIP no existe.
        ValueError: Si la ruta no corresponde a un archivo ZIP válido.
    """
    if not zip_path.exists():
        raise FileNotFoundError(f"No existe el archivo ZIP: {zip_path}")

    if not zipfile.is_zipfile(zip_path):
        raise ValueError(f"El archivo no es un ZIP válido: {zip_path}")


def validate_required_files(zip_path: Path, expected_files: dict[str, str]) -> None:
    """
    Verifica que los CSV requeridos existan dentro del ZIP.

    Args:
        zip_path: Ruta del archivo ZIP.
        expected_files: Diccionario logical_name -> filename.

    Raises:
        ValueError: Si falta algún archivo requerido.
    """
    with zipfile.ZipFile(zip_path) as archive:
        available_files = set(archive.namelist())

    missing_files = [
        filename for filename in expected_files.values() if filename not in available_files
    ]

    if missing_files:
        raise ValueError(
            "Faltan archivos requeridos dentro del ZIP: "
            + ", ".join(sorted(missing_files))
        )


def read_csv_from_zip(zip_path: Path, filename: str) -> pd.DataFrame:
    """
    Lee un CSV desde archive.zip.

    Args:
        zip_path: Ruta del ZIP.
        filename: Nombre del CSV dentro del ZIP.

    Returns:
        DataFrame con los datos leídos.

    Raises:
        RuntimeError: Si pandas no puede leer el CSV.
    """
    try:
        with zipfile.ZipFile(zip_path) as archive:
            with archive.open(filename) as file:
                dataframe = pd.read_csv(file)
        return dataframe
    except Exception as exc:
        raise RuntimeError(f"No fue posible leer {filename}: {exc}") from exc


def extract_mvp_tables(zip_path: Path, logger: logging.Logger) -> dict[str, pd.DataFrame]:
    """
    Extrae las tablas del MVP desde archive.zip.

    Args:
        zip_path: Ruta del archivo ZIP.
        logger: Logger del proyecto.

    Returns:
        Diccionario table_key -> DataFrame.
    """
    validate_archive_path(zip_path)
    validate_required_files(zip_path, MVP_FILES)

    tables: dict[str, pd.DataFrame] = {}

    for table_key, filename in MVP_FILES.items():
        logger.info("Extrayendo tabla %s desde %s", table_key, filename)
        dataframe = read_csv_from_zip(zip_path, filename)
        tables[table_key] = dataframe
        logger.info(
            "Tabla extraída: %s | filas=%d | columnas=%d",
            table_key,
            len(dataframe),
            len(dataframe.columns),
        )

    return tables
