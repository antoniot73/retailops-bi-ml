"""
Pipeline ETL principal de RetailOps BI.

Secuencia:
1. lee configuración;
2. extrae CSVs desde archive.zip;
3. transforma tipos y columnas;
4. ejecuta validaciones pre-carga;
5. crea staging en PostgreSQL;
6. carga staging;
7. crea analytics, vistas BI, calidad y base ML;
8. reporta conteos y estado final.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

try:
    from config import (
        PIPELINE_LOG,
        SQL_CREATE_ANALYTICS,
        SQL_CREATE_STAGING,
        SQL_CREATE_VIEWS,
        SQL_ML_TABLES,
        SQL_QUALITY_CHECKS,
        STAGING_TABLES,
        ensure_project_directories,
        get_archive_path,
        get_database_url,
    )
    from extract import extract_mvp_tables
    from load import (
        build_engine,
        execute_sql_file,
        fetch_table_counts,
        load_staging_tables,
        test_database_connection,
    )
    from logger import configure_logger
    from transform import transform_mvp_tables
    from validate import print_validation_report, run_preload_validations
except ImportError:
    from .config import (
        PIPELINE_LOG,
        SQL_CREATE_ANALYTICS,
        SQL_CREATE_STAGING,
        SQL_CREATE_VIEWS,
        SQL_ML_TABLES,
        SQL_QUALITY_CHECKS,
        STAGING_TABLES,
        ensure_project_directories,
        get_archive_path,
        get_database_url,
    )
    from .extract import extract_mvp_tables
    from .load import (
        build_engine,
        execute_sql_file,
        fetch_table_counts,
        load_staging_tables,
        test_database_connection,
    )
    from .logger import configure_logger
    from .transform import transform_mvp_tables
    from .validate import print_validation_report, run_preload_validations


def print_pipeline_report(
    loaded_counts: dict[str, int],
    sql_counts: dict[str, int],
) -> None:
    """
    Imprime un reporte ejecutivo del pipeline en consola.

    Args:
        loaded_counts: Conteos cargados desde pandas.
        sql_counts: Conteos consultados desde PostgreSQL.

    Returns:
        None.
    """
    print("\n" + "=" * 72)
    print("RETAILOPS BI - ETL FINALIZADO")
    print("=" * 72)

    print("\nFilas cargadas en staging:")
    for table_name, rows in loaded_counts.items():
        print(f"- {table_name:<28} {rows:>10}")

    print("\nConteos verificados en PostgreSQL:")
    for table_name, rows in sql_counts.items():
        print(f"- {table_name:<28} {rows:>10}")

    print(f"\nLog: {PIPELINE_LOG}")
    print("=" * 72)


def run_pipeline() -> None:
    """
    Ejecuta el pipeline ETL completo.

    Raises:
        Exception: Propaga errores críticos después de registrarlos.
    """
    ensure_project_directories()
    logger = configure_logger(PIPELINE_LOG)

    logger.info("Iniciando pipeline RetailOps BI")

    archive_path = get_archive_path()
    database_url = get_database_url()

    logger.info("Archivo ZIP seleccionado: %s", archive_path)

    raw_tables = extract_mvp_tables(archive_path, logger)
    transformed_tables = transform_mvp_tables(raw_tables, logger)

    validation_results = run_preload_validations(transformed_tables, logger)
    print_validation_report(validation_results)

    engine = build_engine(database_url, logger)
    test_database_connection(engine, logger)

    execute_sql_file(engine, SQL_CREATE_STAGING, logger)
    loaded_counts = load_staging_tables(engine, transformed_tables, logger)

    execute_sql_file(engine, SQL_CREATE_ANALYTICS, logger)
    execute_sql_file(engine, SQL_CREATE_VIEWS, logger)
    execute_sql_file(engine, SQL_QUALITY_CHECKS, logger)
    execute_sql_file(engine, SQL_ML_TABLES, logger)

    verification_tables = list(STAGING_TABLES.values()) + [
        "dim_customers",
        "dim_products",
        "dim_sellers",
        "fact_orders",
        "fact_order_items",
        "fact_order_payments",
    ]
    sql_counts = fetch_table_counts(engine, verification_tables, logger)

    print_pipeline_report(loaded_counts, sql_counts)
    logger.info("Pipeline RetailOps BI finalizado correctamente.")


def main() -> None:
    """
    Punto de entrada controlado del script.

    Returns:
        None.
    """
    try:
        run_pipeline()
    except Exception as exc:
        logging.getLogger("retailops").exception("Pipeline finalizado con error: %s", exc)
        print("\nERROR: El pipeline no pudo completarse.")
        print(f"Detalle: {exc}")
        print(f"Revisa el log: {PIPELINE_LOG}")
        sys.exit(1)


if __name__ == "__main__":
    main()
