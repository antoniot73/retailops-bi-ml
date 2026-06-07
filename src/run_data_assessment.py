"""
Ejecutor inicial del proyecto RetailOps BI.

Este script realiza la primera fase material:
1. valida existencia del dataset;
2. perfila los 9 CSV del archivo archive.zip;
3. ejecuta controles iniciales de calidad;
4. genera reportes en la carpeta reports;
5. registra bitácora en logs/data_assessment.log.
"""

from __future__ import annotations

import logging
from pathlib import Path

from config import (
    DATA_ASSESSMENT_LOG,
    DATA_PROFILE_CSV,
    DATA_PROFILE_MD,
    DATA_QUALITY_CSV,
    DATA_QUALITY_MD,
    ensure_project_directories,
    get_archive_path,
)
from logger import configure_logger
from profile_dataset import (
    print_profile_console_report,
    profile_dataset,
    write_profile_reports,
)
from validate_dataset import (
    print_quality_console_report,
    run_quality_checks,
    write_quality_reports,
)


def run_assessment(zip_path: Path, logger: logging.Logger) -> None:
    """
    Ejecuta el diagnóstico inicial completo del dataset.

    Args:
        zip_path: Ruta del archivo archive.zip.
        logger: Logger configurado.

    Returns:
        None.
    """
    logger.info("Iniciando diagnóstico del dataset: %s", zip_path)

    profiles = profile_dataset(zip_path, logger)
    write_profile_reports(profiles, DATA_PROFILE_CSV, DATA_PROFILE_MD)
    print_profile_console_report(profiles)

    quality_results = run_quality_checks(zip_path, logger)
    write_quality_reports(quality_results, DATA_QUALITY_CSV, DATA_QUALITY_MD)
    print_quality_console_report(quality_results)

    logger.info("Reporte de perfilado generado: %s", DATA_PROFILE_MD)
    logger.info("Reporte de calidad generado: %s", DATA_QUALITY_MD)


def main() -> None:
    """
    Controla la ejecución principal del diagnóstico inicial.

    La función aplica programación estructurada: preparación, selección de ruta,
    ejecución secuencial del diagnóstico, manejo de excepciones y reporte final.
    """
    ensure_project_directories()
    logger = configure_logger(DATA_ASSESSMENT_LOG)

    try:
        zip_path = get_archive_path()

        if not zip_path.exists():
            print("\nNo se encontró archive.zip.")
            print("Coloca el archivo en: data/raw/archive.zip")
            logger.error("Archivo ZIP no encontrado: %s", zip_path)
            return

        run_assessment(zip_path, logger)

        print("\nDiagnóstico inicial completado.")
        print(f"Perfil: {DATA_PROFILE_MD}")
        print(f"Calidad: {DATA_QUALITY_MD}")
        print(f"Log: {DATA_ASSESSMENT_LOG}")

    except FileNotFoundError as exc:
        logger.error("Archivo no encontrado: %s", exc)
        print(f"Error de archivo: {exc}")
    except ValueError as exc:
        logger.error("Error de validación: %s", exc)
        print(f"Error de validación: {exc}")
    except Exception as exc:
        logger.exception("Error inesperado: %s", exc)
        print("Ocurrió un error inesperado. Revisa la bitácora en logs/.")


if __name__ == "__main__":
    main()
