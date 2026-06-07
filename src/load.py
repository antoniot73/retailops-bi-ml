"""
Carga a PostgreSQL para RetailOps BI.

Este módulo crea tablas, carga staging, ejecuta transformaciones SQL
y valida conteos básicos en PostgreSQL.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

try:
    from config import STAGING_TABLES
except ImportError:
    from .config import STAGING_TABLES


def build_engine(database_url: str, logger: logging.Logger) -> Engine:
    """
    Construye un engine SQLAlchemy para PostgreSQL.

    Args:
        database_url: Cadena de conexión.
        logger: Logger del proyecto.

    Returns:
        Engine de SQLAlchemy.

    Raises:
        RuntimeError: Si no se puede crear el engine.
    """
    try:
        engine = create_engine(database_url, pool_pre_ping=True)
        logger.info("Engine SQLAlchemy creado correctamente.")
        return engine
    except Exception as exc:
        raise RuntimeError(f"No fue posible crear el engine PostgreSQL: {exc}") from exc


def test_database_connection(engine: Engine, logger: logging.Logger) -> None:
    """
    Prueba la conexión a PostgreSQL.

    Args:
        engine: Engine de SQLAlchemy.
        logger: Logger del proyecto.

    Raises:
        RuntimeError: Si la conexión falla.
    """
    try:
        with engine.connect() as connection:
            version = connection.execute(text("SELECT version();")).scalar_one()
        logger.info("Conexión PostgreSQL verificada: %s", version)
    except Exception as exc:
        raise RuntimeError(f"No fue posible conectar a PostgreSQL: {exc}") from exc


def execute_sql_file(engine: Engine, sql_path: Path, logger: logging.Logger) -> None:
    """
    Ejecuta un archivo SQL completo.

    Args:
        engine: Engine de SQLAlchemy.
        sql_path: Ruta del archivo SQL.
        logger: Logger del proyecto.

    Raises:
        FileNotFoundError: Si el archivo no existe.
        RuntimeError: Si la ejecución SQL falla.
    """
    if not sql_path.exists():
        raise FileNotFoundError(f"No existe el archivo SQL: {sql_path}")

    sql_text = sql_path.read_text(encoding="utf-8")

    if not sql_text.strip():
        logger.warning("Archivo SQL vacío, se omite: %s", sql_path)
        return

    raw_connection = engine.raw_connection()

    try:
        cursor = raw_connection.cursor()
        cursor.execute(sql_text)
        raw_connection.commit()
        cursor.close()
        logger.info("Script SQL ejecutado: %s", sql_path.name)
    except Exception as exc:
        raw_connection.rollback()
        logger.exception("Error ejecutando SQL: %s", sql_path)
        raise RuntimeError(f"Error ejecutando {sql_path.name}: {exc}") from exc
    finally:
        raw_connection.close()


def load_dataframe_to_table(
    engine: Engine,
    dataframe: pd.DataFrame,
    table_name: str,
    logger: logging.Logger,
    chunksize: int = 10_000,
) -> int:
    """
    Carga un DataFrame a una tabla PostgreSQL existente.

    Args:
        engine: Engine de SQLAlchemy.
        dataframe: Datos a cargar.
        table_name: Nombre de la tabla destino.
        logger: Logger del proyecto.
        chunksize: Tamaño de lote para inserción.

    Returns:
        Número de filas cargadas.

    Raises:
        RuntimeError: Si la carga falla.
    """
    try:
        dataframe.to_sql(
            name=table_name,
            con=engine,
            if_exists="append",
            index=False,
            method="multi",
            chunksize=chunksize,
        )
        loaded_rows = len(dataframe)
        logger.info("Tabla cargada: %s | filas=%d", table_name, loaded_rows)
        return loaded_rows
    except Exception as exc:
        logger.exception("Error cargando tabla %s", table_name)
        raise RuntimeError(f"Error cargando tabla {table_name}: {exc}") from exc


def load_staging_tables(
    engine: Engine,
    tables: dict[str, pd.DataFrame],
    logger: logging.Logger,
) -> dict[str, int]:
    """
    Carga todas las tablas staging del MVP.

    Args:
        engine: Engine de SQLAlchemy.
        tables: Diccionario table_key -> DataFrame.
        logger: Logger del proyecto.

    Returns:
        Diccionario staging_table_name -> filas cargadas.
    """
    loaded_counts: dict[str, int] = {}

    for table_key, table_name in STAGING_TABLES.items():
        if table_key not in tables:
            raise KeyError(f"No existe DataFrame para la tabla lógica: {table_key}")

        loaded_counts[table_name] = load_dataframe_to_table(
            engine=engine,
            dataframe=tables[table_key],
            table_name=table_name,
            logger=logger,
        )

    return loaded_counts


def fetch_table_counts(
    engine: Engine,
    table_names: list[str],
    logger: logging.Logger,
) -> dict[str, int]:
    """
    Consulta conteos de filas para una lista de tablas.

    Args:
        engine: Engine de SQLAlchemy.
        table_names: Nombres de tablas.
        logger: Logger del proyecto.

    Returns:
        Diccionario table_name -> conteo.
    """
    counts: dict[str, int] = {}

    with engine.connect() as connection:
        for table_name in table_names:
            try:
                query = text(f"SELECT COUNT(*) FROM {table_name};")
                counts[table_name] = int(connection.execute(query).scalar_one())
                logger.info("Conteo SQL: %s=%d", table_name, counts[table_name])
            except Exception as exc:
                logger.warning("No se pudo consultar conteo de %s: %s", table_name, exc)
                counts[table_name] = -1

    return counts
