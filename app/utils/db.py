"""
Utilidades de conexión y consulta SQL para el dashboard RetailOps BI.

El módulo soporta dos modos:
1. Ejecución local con archivo .env en la raíz del proyecto.
2. Ejecución en Streamlit Cloud usando st.secrets["DATABASE_URL"].

El diseño evita exponer credenciales, usa cache para el engine y centraliza
las consultas a PostgreSQL/Neon.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Final
from urllib.parse import parse_qs, urlparse, urlunparse

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine


PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parents[2]
ENV_PATH: Final[Path] = PROJECT_ROOT / ".env"

PLACEHOLDER_TOKENS: Final[list[str]] = [
    "tu_",
    "nueva_",
    "password",
    "host_real",
    "contraseña_real",
    "ep-xxxxx",
    "algo-real",
]


def configure_logger() -> logging.Logger:
    """
    Configura y devuelve el logger del módulo.

    Returns:
        Logger configurado.
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    return logging.getLogger("retailops.streamlit.db")


def load_local_environment() -> None:
    """
    Carga variables de entorno desde .env cuando existe.

    Returns:
        None.
    """
    if ENV_PATH.exists():
        load_dotenv(ENV_PATH, override=True)


def get_database_url_from_streamlit_secrets() -> str:
    """
    Intenta obtener DATABASE_URL desde st.secrets.

    Returns:
        Cadena de conexión o cadena vacía si no existe.
    """
    try:
        value = st.secrets.get("DATABASE_URL", "")
    except Exception:
        value = ""

    if value is None:
        return ""

    return str(value).strip()


def get_database_url_from_environment() -> str:
    """
    Obtiene DATABASE_URL desde variables de entorno locales.

    Returns:
        Cadena de conexión o cadena vacía si no existe.
    """
    load_local_environment()
    return os.getenv("DATABASE_URL", "").strip()


def mask_database_url(database_url: str) -> str:
    """
    Oculta la contraseña dentro de una URL PostgreSQL.

    Args:
        database_url: Cadena de conexión original.

    Returns:
        Cadena de conexión con contraseña enmascarada.
    """
    parsed = urlparse(database_url)

    if parsed.password is None:
        return database_url

    user = parsed.username or ""
    host = parsed.hostname or ""
    port = f":{parsed.port}" if parsed.port else ""
    netloc = f"{user}:***@{host}{port}"

    return urlunparse(
        (
            parsed.scheme,
            netloc,
            parsed.path,
            parsed.params,
            parsed.query,
            parsed.fragment,
        )
    )


def contains_placeholder(database_url: str) -> bool:
    """
    Evalúa si la URL contiene valores de ejemplo.

    Args:
        database_url: Cadena de conexión.

    Returns:
        True si contiene tokens de placeholder; False en caso contrario.
    """
    normalized = database_url.lower()

    for token in PLACEHOLDER_TOKENS:
        if token in normalized:
            return True

    return False


def validate_database_url(database_url: str) -> str:
    """
    Valida y normaliza DATABASE_URL.

    Args:
        database_url: Cadena de conexión a PostgreSQL/Neon.

    Returns:
        URL validada y normalizada.

    Raises:
        ValueError: Si la URL está vacía, incompleta o contiene placeholders.
    """
    if not database_url:
        raise ValueError("DATABASE_URL no está definida.")

    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)

    parsed = urlparse(database_url)

    if parsed.scheme != "postgresql":
        raise ValueError("DATABASE_URL debe iniciar con postgresql://")

    if not parsed.username or not parsed.password or not parsed.hostname:
        raise ValueError("DATABASE_URL debe incluir usuario, contraseña y host.")

    if not parsed.path or parsed.path == "/":
        raise ValueError("DATABASE_URL debe incluir nombre de base de datos.")

    if contains_placeholder(database_url):
        raise ValueError("DATABASE_URL contiene valores de ejemplo.")

    return ensure_sslmode(database_url)


def ensure_sslmode(database_url: str) -> str:
    """
    Agrega sslmode=require si la URL no lo incluye.

    Args:
        database_url: Cadena de conexión PostgreSQL.

    Returns:
        URL con sslmode=require.
    """
    parsed = urlparse(database_url)
    query = parse_qs(parsed.query)

    if "sslmode" in query:
        return database_url

    separator = "&" if parsed.query else "?"
    return f"{database_url}{separator}sslmode=require"


def get_database_url() -> str:
    """
    Obtiene DATABASE_URL desde Streamlit secrets o .env.

    Returns:
        URL validada de PostgreSQL.

    Raises:
        ValueError: Si no se encuentra o no es válida.
    """
    database_url = get_database_url_from_streamlit_secrets()

    if not database_url:
        database_url = get_database_url_from_environment()

    return validate_database_url(database_url)


def get_database_url_summary() -> dict[str, Any]:
    """
    Genera un resumen seguro de la cadena de conexión.

    Returns:
        Diccionario sin contraseña con información de conexión.
    """
    try:
        database_url = get_database_url()
        parsed = urlparse(database_url)
        return {
            "has_database_url": True,
            "scheme": parsed.scheme,
            "user": parsed.username,
            "host": parsed.hostname,
            "database": parsed.path.lstrip("/"),
            "is_neon_host": "neon.tech" in (parsed.hostname or ""),
            "is_pooler": "-pooler" in (parsed.hostname or ""),
            "masked_url": mask_database_url(database_url),
        }
    except Exception as exc:
        return {
            "has_database_url": False,
            "error": str(exc),
        }


@st.cache_resource(show_spinner=False)
def get_engine() -> Engine:
    """
    Crea y cachea un engine SQLAlchemy.

    Returns:
        Engine SQLAlchemy listo para consultas.
    """
    logger = configure_logger()
    database_url = get_database_url()
    logger.info("Creando engine para %s", mask_database_url(database_url))
    return create_engine(database_url, pool_pre_ping=True)


@st.cache_data(ttl=600, show_spinner=False)
def read_sql(query: str) -> pd.DataFrame:
    """
    Ejecuta una consulta SQL y devuelve un DataFrame.

    Args:
        query: Consulta SQL de solo lectura.

    Returns:
        DataFrame con los resultados.

    Raises:
        RuntimeError: Si la consulta falla.
    """
    logger = configure_logger()

    if not query or not query.strip():
        raise ValueError("La consulta SQL está vacía.")

    try:
        engine = get_engine()
        with engine.connect() as connection:
            df = pd.read_sql_query(text(query), connection)
        logger.info("Consulta ejecutada correctamente. filas=%s", len(df))
        return df
    except Exception as exc:
        logger.exception("Error al ejecutar consulta SQL: %s", exc)
        raise RuntimeError(f"No se pudo ejecutar la consulta SQL: {exc}") from exc


def clear_query_cache() -> None:
    """
    Limpia cache de datos y recursos de Streamlit.

    Returns:
        None.
    """
    st.cache_data.clear()
    st.cache_resource.clear()
