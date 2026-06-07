"""
Perfilado inicial del dataset Olist.

Este módulo lee los CSV contenidos en archive.zip, calcula estructura,
nulos, duplicados por llave candidata, rangos de fechas y genera reportes.
"""

from __future__ import annotations

import logging
import zipfile
from pathlib import Path
from typing import Any

import pandas as pd

from config import EXPECTED_FILES, PRIMARY_KEY_CANDIDATES


def validate_archive_exists(zip_path: Path) -> None:
    """
    Valida que el archivo ZIP exista.

    Args:
        zip_path: Ruta del archivo ZIP.

    Raises:
        FileNotFoundError: Si el archivo no existe.
    """
    if not zip_path.exists():
        raise FileNotFoundError(
            f"No se encontró {zip_path}. Coloca archive.zip en data/raw/."
        )


def list_zip_members(zip_path: Path) -> list[str]:
    """
    Lista los archivos disponibles dentro del ZIP.

    Args:
        zip_path: Ruta del archivo ZIP.

    Returns:
        Lista de nombres de archivos dentro del ZIP.
    """
    validate_archive_exists(zip_path)

    try:
        with zipfile.ZipFile(zip_path, "r") as archive:
            members = archive.namelist()
    except zipfile.BadZipFile as exc:
        raise ValueError(f"El archivo no es un ZIP válido: {zip_path}") from exc

    return members


def validate_expected_files(zip_path: Path, expected_files: dict[str, str]) -> None:
    """
    Valida que los CSV esperados estén presentes en el ZIP.

    Args:
        zip_path: Ruta del archivo ZIP.
        expected_files: Diccionario nombre lógico -> archivo esperado.

    Raises:
        ValueError: Si falta algún archivo esperado.
    """
    members = set(list_zip_members(zip_path))
    missing_files: list[str] = []

    for file_name in expected_files.values():
        if file_name not in members:
            missing_files.append(file_name)

    if missing_files:
        missing_text = ", ".join(missing_files)
        raise ValueError(f"Faltan archivos en el ZIP: {missing_text}")


def read_csv_from_zip(zip_path: Path, member_name: str) -> pd.DataFrame:
    """
    Lee un CSV específico desde el ZIP.

    Args:
        zip_path: Ruta del archivo ZIP.
        member_name: Nombre del CSV dentro del ZIP.

    Returns:
        DataFrame con los datos del CSV.

    Raises:
        ValueError: Si el archivo no puede leerse.
    """
    try:
        with zipfile.ZipFile(zip_path, "r") as archive:
            with archive.open(member_name) as file:
                dataframe = pd.read_csv(file)
    except Exception as exc:
        raise ValueError(f"No se pudo leer {member_name}: {exc}") from exc

    return dataframe


def count_duplicate_keys(dataframe: pd.DataFrame, key_columns: list[str]) -> int:
    """
    Cuenta duplicados para una llave candidata.

    Args:
        dataframe: DataFrame a evaluar.
        key_columns: Columnas que conforman la llave candidata.

    Returns:
        Número de registros duplicados por la llave. Si faltan columnas, devuelve -1.
    """
    missing_columns = [column for column in key_columns if column not in dataframe.columns]

    if missing_columns:
        return -1

    return int(dataframe.duplicated(subset=key_columns).sum())


def detect_date_ranges(dataframe: pd.DataFrame) -> dict[str, str]:
    """
    Detecta rangos mínimo y máximo de columnas que parecen fechas.

    Args:
        dataframe: DataFrame a perfilar.

    Returns:
        Diccionario columna -> rango textual.
    """
    date_ranges: dict[str, str] = {}

    for column in dataframe.columns:
        column_lower = column.lower()
        is_date_like = "date" in column_lower or "timestamp" in column_lower

        if is_date_like:
            parsed_dates = pd.to_datetime(dataframe[column], errors="coerce")
            valid_dates = parsed_dates.dropna()

            if len(valid_dates) > 0:
                min_value = valid_dates.min().strftime("%Y-%m-%d")
                max_value = valid_dates.max().strftime("%Y-%m-%d")
                date_ranges[column] = f"{min_value} a {max_value}"
            else:
                date_ranges[column] = "sin fechas válidas"

    return date_ranges


def summarize_nulls(dataframe: pd.DataFrame) -> str:
    """
    Resume nulos por columna en formato compacto.

    Args:
        dataframe: DataFrame a evaluar.

    Returns:
        Texto con columnas que tienen nulos y sus conteos.
    """
    null_counts = dataframe.isna().sum()
    null_counts = null_counts[null_counts > 0].sort_values(ascending=False)

    if null_counts.empty:
        return "sin nulos"

    parts: list[str] = []

    for column, value in null_counts.items():
        parts.append(f"{column}: {int(value)}")

    return "; ".join(parts)


def profile_single_file(
    zip_path: Path,
    logical_name: str,
    member_name: str,
    logger: logging.Logger,
) -> dict[str, Any]:
    """
    Genera el perfil de un archivo CSV del ZIP.

    Args:
        zip_path: Ruta del ZIP.
        logical_name: Nombre lógico de la tabla.
        member_name: Nombre del archivo CSV.
        logger: Logger configurado.

    Returns:
        Diccionario con métricas de perfilado.
    """
    logger.info("Perfilando archivo: %s", member_name)
    dataframe = read_csv_from_zip(zip_path, member_name)

    key_columns = PRIMARY_KEY_CANDIDATES.get(logical_name, [])
    duplicate_keys = count_duplicate_keys(dataframe, key_columns) if key_columns else -1
    date_ranges = detect_date_ranges(dataframe)

    profile: dict[str, Any] = {
        "logical_name": logical_name,
        "file_name": member_name,
        "rows": int(dataframe.shape[0]),
        "columns": int(dataframe.shape[1]),
        "column_names": ", ".join(dataframe.columns),
        "key_candidate": ", ".join(key_columns) if key_columns else "no definida",
        "duplicate_key_rows": duplicate_keys,
        "total_nulls": int(dataframe.isna().sum().sum()),
        "null_summary": summarize_nulls(dataframe),
        "date_ranges": "; ".join([f"{k}: {v}" for k, v in date_ranges.items()])
        if date_ranges
        else "no aplica",
    }

    logger.info(
        "Archivo perfilado: %s | filas=%s | columnas=%s",
        member_name,
        profile["rows"],
        profile["columns"],
    )

    return profile


def profile_dataset(zip_path: Path, logger: logging.Logger) -> list[dict[str, Any]]:
    """
    Perfil completo de los archivos esperados del dataset.

    Args:
        zip_path: Ruta del archivo ZIP.
        logger: Logger configurado.

    Returns:
        Lista de perfiles por archivo.
    """
    validate_expected_files(zip_path, EXPECTED_FILES)

    profiles: list[dict[str, Any]] = []

    for logical_name, member_name in EXPECTED_FILES.items():
        profile = profile_single_file(zip_path, logical_name, member_name, logger)
        profiles.append(profile)

    return profiles


def write_profile_reports(
    profiles: list[dict[str, Any]],
    csv_path: Path,
    markdown_path: Path,
) -> None:
    """
    Escribe los reportes de perfilado en CSV y Markdown.

    Args:
        profiles: Lista de perfiles calculados.
        csv_path: Ruta de salida CSV.
        markdown_path: Ruta de salida Markdown.

    Returns:
        None.
    """
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)

    dataframe = pd.DataFrame(profiles)
    dataframe.to_csv(csv_path, index=False)

    markdown_lines = [
        "# Perfil inicial del dataset Olist",
        "",
        "| Tabla | Archivo | Filas | Columnas | Llave candidata | Duplicados llave | Nulos totales |",
        "|---|---|---:|---:|---|---:|---:|",
    ]

    for profile in profiles:
        markdown_lines.append(
            "| {logical_name} | {file_name} | {rows} | {columns} | {key_candidate} | {duplicate_key_rows} | {total_nulls} |".format(
                **profile
            )
        )

    markdown_lines.extend(
        [
            "",
            "## Resumen de nulos y fechas",
            "",
        ]
    )

    for profile in profiles:
        markdown_lines.append(f"### {profile['logical_name']}")
        markdown_lines.append("")
        markdown_lines.append(f"- Archivo: `{profile['file_name']}`")
        markdown_lines.append(f"- Nulos: {profile['null_summary']}")
        markdown_lines.append(f"- Rangos de fechas: {profile['date_ranges']}")
        markdown_lines.append("")

    markdown_path.write_text("\n".join(markdown_lines), encoding="utf-8")


def print_profile_console_report(profiles: list[dict[str, Any]]) -> None:
    """
    Imprime un resumen claro del perfilado en consola.

    Args:
        profiles: Lista de perfiles calculados.

    Returns:
        None.
    """
    print("\n" + "=" * 72)
    print("RETAILOPS BI - PERFIL INICIAL DEL DATASET")
    print("=" * 72)

    for profile in profiles:
        print(
            f"{profile['logical_name']:<22} "
            f"filas={profile['rows']:<10} "
            f"columnas={profile['columns']:<4} "
            f"duplicados_llave={profile['duplicate_key_rows']}"
        )

    print("=" * 72)
