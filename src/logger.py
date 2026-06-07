"""
Configuración de logging para RetailOps BI.

El módulo crea bitácora en archivo y salida informativa en consola.
"""

from __future__ import annotations

import logging
from pathlib import Path


def configure_logger(log_path: Path, logger_name: str = "retailops") -> logging.Logger:
    """
    Configura y devuelve un logger reutilizable.

    Args:
        log_path: Ruta del archivo donde se guardará la bitácora.
        logger_name: Nombre lógico del logger.

    Returns:
        Logger configurado con salida a archivo y consola.
    """
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(logger_name)
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    logger.propagate = False

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

    file_handler = logging.FileHandler(log_path, mode="w", encoding="utf-8")
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger
