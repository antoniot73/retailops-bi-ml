"""
Verificador de vistas SQL del proyecto RetailOps BI.

Este script valida que las vistas principales creadas en PostgreSQL/Neon
respondan correctamente mediante consultas COUNT(*).

Cumple programación estructurada:
- modularización mediante funciones
- secuencia clara de ejecución
- selección con if/else
- iteración sobre vistas
- manejo de excepciones
- logging
- reporte claro en consola
- docstrings
- type annotations
"""

from __future__ import annotations

import logging
from typing import Final

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from config import get_database_url


VIEWS_TO_CHECK: Final[list[str]] = [
    "vw_sales_summary",
    "vw_sales_by_month",
    "vw_sales_by_state",
    "vw_sales_by_category",
    "vw_delivery_performance",
    "vw_data_quality_summary",
    "vw_ml_training_dataset",
]


def configure_logger() -> logging.Logger:
    """
    Configura la bitácora de ejecución.

    Returns:
        Logger configurado para mostrar eventos en consola.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    return logging.getLogger("retailops.check_views")


def create_sqlalchemy_engine(database_url: str) -> Engine:
    """
    Crea un engine SQLAlchemy para PostgreSQL.

    Args:
        database_url: Cadena de conexión PostgreSQL/Neon.

    Returns:
        Engine SQLAlchemy listo para ejecutar consultas.

    Raises:
        RuntimeError: Si no se puede crear el engine.
    """
    try:
        engine = create_engine(database_url, pool_pre_ping=True)
        return engine
    except Exception as exc:
        raise RuntimeError(f"No se pudo crear el engine SQLAlchemy: {exc}") from exc


def count_view_rows(engine: Engine, view_name: str) -> int:
    """
    Cuenta las filas de una vista SQL.

    Args:
        engine: Engine SQLAlchemy activo.
        view_name: Nombre de la vista SQL a consultar.

    Returns:
        Número de filas de la vista.

    Raises:
        RuntimeError: Si la consulta falla.
    """
    query = text(f"SELECT COUNT(*) FROM {view_name}")

    try:
        with engine.connect() as connection:
            result = connection.execute(query).scalar()
    except Exception as exc:
        raise RuntimeError(f"No se pudo consultar la vista {view_name}: {exc}") from exc

    if result is None:
        return 0

    return int(result)


def check_views(engine: Engine, views: list[str], logger: logging.Logger) -> dict[str, int]:
    """
    Verifica una lista de vistas SQL y devuelve sus conteos.

    Args:
        engine: Engine SQLAlchemy activo.
        views: Lista de vistas a validar.
        logger: Logger para bitácora de eventos.

    Returns:
        Diccionario con nombre de vista y conteo de filas.
    """
    counts: dict[str, int] = {}

    if not views:
        logger.warning("No se proporcionaron vistas para verificar.")
        return counts

    for view_name in views:
        logger.info("Verificando vista: %s", view_name)
        row_count = count_view_rows(engine, view_name)
        counts[view_name] = row_count

    return counts


def print_report(counts: dict[str, int]) -> None:
    """
    Imprime un reporte claro de resultados en consola.

    Args:
        counts: Diccionario con conteos por vista.

    Returns:
        None.
    """
    print("\n" + "=" * 72)
    print("RETAILOPS BI - VERIFICACIÓN DE VISTAS SQL")
    print("=" * 72)

    if not counts:
        print("No se obtuvieron resultados.")
    else:
        for view_name, row_count in counts.items():
            print(f"{view_name:<35} filas={row_count}")

    print("=" * 72)


def main() -> None:
    """
    Orquesta la verificación de vistas SQL.

    Secuencia:
    1. Configura logging.
    2. Lee DATABASE_URL desde .env.
    3. Crea engine SQLAlchemy.
    4. Consulta cada vista.
    5. Imprime reporte.
    """
    logger = configure_logger()
    engine: Engine | None = None

    try:
        logger.info("Iniciando verificación de vistas SQL.")
        database_url = get_database_url()
        engine = create_sqlalchemy_engine(database_url)
        counts = check_views(engine, VIEWS_TO_CHECK, logger)
        print_report(counts)
        logger.info("Verificación de vistas finalizada correctamente.")
    except Exception as exc:
        logger.exception("La verificación de vistas falló: %s", exc)
        print("\nERROR: No se pudo completar la verificación de vistas.")
        print(f"Detalle: {exc}")
    finally:
        if engine is not None:
            engine.dispose()
            logger.info("Engine SQLAlchemy cerrado correctamente.")


if __name__ == "__main__":
    main()