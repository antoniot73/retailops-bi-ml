"""
Configuración central del proyecto RetailOps BI.

Este módulo concentra rutas, nombres de archivos esperados, salidas de reportes,
scripts SQL, parámetros de ejecución y validación segura de DATABASE_URL.

No contiene credenciales reales. Las credenciales deben vivir únicamente en el
archivo .env local o en los secretos del servicio de despliegue.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Final
from urllib.parse import urlparse, urlunparse

from dotenv import load_dotenv


LOGGER: Final[logging.Logger] = logging.getLogger("retailops")

PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parents[1]
DATA_DIR: Final[Path] = PROJECT_ROOT / "data"
RAW_DIR: Final[Path] = DATA_DIR / "raw"
REPORTS_DIR: Final[Path] = PROJECT_ROOT / "reports"
LOGS_DIR: Final[Path] = PROJECT_ROOT / "logs"
SQL_DIR: Final[Path] = PROJECT_ROOT / "sql"

ARCHIVE_FILENAME: Final[str] = "archive.zip"
LOCAL_ARCHIVE_PATH: Final[Path] = RAW_DIR / ARCHIVE_FILENAME
SANDBOX_ARCHIVE_PATH: Final[Path] = Path("/mnt/data/archive.zip")

DATA_PROFILE_CSV: Final[Path] = REPORTS_DIR / "data_profile.csv"
DATA_PROFILE_MD: Final[Path] = REPORTS_DIR / "data_profile.md"
DATA_QUALITY_CSV: Final[Path] = REPORTS_DIR / "data_quality_report.csv"
DATA_QUALITY_MD: Final[Path] = REPORTS_DIR / "data_quality_report.md"

DATA_ASSESSMENT_LOG: Final[Path] = LOGS_DIR / "data_assessment.log"
PIPELINE_LOG: Final[Path] = LOGS_DIR / "pipeline.log"

SQL_CREATE_STAGING: Final[Path] = SQL_DIR / "01_create_staging_tables.sql"
SQL_CREATE_ANALYTICS: Final[Path] = SQL_DIR / "02_create_analytics_tables.sql"
SQL_CREATE_VIEWS: Final[Path] = SQL_DIR / "03_create_views.sql"
SQL_QUALITY_CHECKS: Final[Path] = SQL_DIR / "04_quality_checks.sql"
SQL_ML_TABLES: Final[Path] = SQL_DIR / "05_ml_tables.sql"

EXPECTED_FILES: Final[dict[str, str]] = {
    "orders": "olist_orders_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "products": "olist_products_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
    "payments": "olist_order_payments_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "reviews": "olist_order_reviews_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
}

MVP_FILES: Final[dict[str, str]] = {
    "orders": EXPECTED_FILES["orders"],
    "order_items": EXPECTED_FILES["order_items"],
    "customers": EXPECTED_FILES["customers"],
    "products": EXPECTED_FILES["products"],
    "category_translation": EXPECTED_FILES["category_translation"],
    "payments": EXPECTED_FILES["payments"],
    "sellers": EXPECTED_FILES["sellers"],
}

STAGING_TABLES: Final[dict[str, str]] = {
    "orders": "stg_orders",
    "order_items": "stg_order_items",
    "customers": "stg_customers",
    "products": "stg_products",
    "category_translation": "stg_category_translation",
    "payments": "stg_payments",
    "sellers": "stg_sellers",
}

PRIMARY_KEY_CANDIDATES: Final[dict[str, list[str]]] = {
    "orders": ["order_id"],
    "customers": ["customer_id"],
    "products": ["product_id"],
    "sellers": ["seller_id"],
    "category_translation": ["product_category_name"],
    "order_items": ["order_id", "order_item_id"],
    "payments": ["order_id", "payment_sequential"],
    "reviews": ["review_id"],
    "geolocation": [
        "geolocation_zip_code_prefix",
        "geolocation_lat",
        "geolocation_lng",
    ],
}

DATE_COLUMNS: Final[dict[str, list[str]]] = {
    "orders": [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ],
    "order_items": ["shipping_limit_date"],
}

NUMERIC_COLUMNS: Final[dict[str, list[str]]] = {
    "order_items": ["price", "freight_value"],
    "payments": ["payment_value"],
    "products": [
        "product_name_lenght",
        "product_description_lenght",
        "product_photos_qty",
        "product_weight_g",
        "product_length_cm",
        "product_height_cm",
        "product_width_cm",
    ],
}

INTEGER_COLUMNS: Final[dict[str, list[str]]] = {
    "order_items": ["order_item_id"],
    "payments": ["payment_sequential", "payment_installments"],
    "customers": ["customer_zip_code_prefix"],
    "sellers": ["seller_zip_code_prefix"],
}

PLACEHOLDER_TOKENS: Final[tuple[str, ...]] = (
    "TU_",
    "NUEVA_",
    "PASSWORD",
    "CONTRASEÑA",
    "HOST_REAL",
    "CONTRASENA_REAL",
    "CONTRASEÑA_REAL",
    "EP-XXXXX",
    "XXXXX",
    "EP-ALGO-REAL",
    "ALGO-REAL",
    "USUARIO",
    "PASSWORD_AQUI",
)

NEON_HOST_SUFFIX: Final[str] = ".neon.tech"


def ensure_project_directories() -> None:
    """
    Crea los directorios operativos necesarios si no existen.

    Returns:
        None.
    """
    for directory in [DATA_DIR, RAW_DIR, REPORTS_DIR, LOGS_DIR, SQL_DIR]:
        directory.mkdir(parents=True, exist_ok=True)


def get_archive_path() -> Path:
    """
    Obtiene la ruta del archivo archive.zip.

    Returns:
        Ruta esperada del archivo ZIP.
    """
    if LOCAL_ARCHIVE_PATH.exists():
        return LOCAL_ARCHIVE_PATH

    if SANDBOX_ARCHIVE_PATH.exists():
        return SANDBOX_ARCHIVE_PATH

    return LOCAL_ARCHIVE_PATH


def load_environment() -> None:
    """
    Carga variables de entorno desde .env si el archivo existe.

    El parámetro override=True garantiza que el .env del proyecto tenga prioridad
    sobre variables antiguas de la sesión de terminal.

    Returns:
        None.
    """
    env_path = PROJECT_ROOT / ".env"

    if env_path.exists():
        load_dotenv(env_path, override=True)
        LOGGER.info("Variables de entorno cargadas desde .env")
    else:
        LOGGER.warning("No se encontró archivo .env en la raíz del proyecto")


def normalize_database_url(database_url: str) -> str:
    """
    Normaliza la cadena de conexión para compatibilidad con SQLAlchemy.

    Args:
        database_url: Cadena de conexión original.

    Returns:
        Cadena de conexión normalizada.
    """
    cleaned_url = database_url.strip()

    if cleaned_url.startswith("postgres://"):
        cleaned_url = cleaned_url.replace("postgres://", "postgresql://", 1)

    return cleaned_url


def contains_placeholder(value: str) -> bool:
    """
    Detecta si un valor contiene tokens típicos de ejemplo o placeholder.

    Args:
        value: Texto a evaluar.

    Returns:
        True si el texto contiene marcadores de ejemplo; False en caso contrario.
    """
    normalized_value = value.upper()

    for token in PLACEHOLDER_TOKENS:
        if token in normalized_value:
            return True

    return False


def should_require_neon_host() -> bool:
    """
    Determina si se debe exigir host de Neon.

    Por defecto se exige Neon porque este proyecto se está configurando con Neon.
    Puede desactivarse con REQUIRE_NEON_HOST=false en .env para usar otro PostgreSQL.

    Returns:
        True si debe validarse que el host sea de Neon.
    """
    raw_value = os.getenv("REQUIRE_NEON_HOST", "true").strip().lower()

    if raw_value in {"false", "0", "no", "n"}:
        return False

    return True


def validate_database_url(database_url: str) -> str:
    """
    Valida que DATABASE_URL sea una conexión PostgreSQL usable y no un ejemplo.

    Args:
        database_url: Cadena de conexión PostgreSQL.

    Returns:
        La cadena de conexión normalizada si es válida.

    Raises:
        ValueError: Si la URL está vacía, incompleta, no es PostgreSQL o contiene
            valores de ejemplo.
    """
    normalized_url = normalize_database_url(database_url)

    if not normalized_url:
        raise ValueError("DATABASE_URL está vacía.")

    if contains_placeholder(normalized_url):
        raise ValueError(
            "DATABASE_URL contiene valores de ejemplo. Copia la cadena real "
            "desde Neon > Connect > Connection string."
        )

    parsed_url = urlparse(normalized_url)

    if parsed_url.scheme != "postgresql":
        raise ValueError(
            "DATABASE_URL debe iniciar con postgresql://. "
            f"Valor detectado: {parsed_url.scheme or 'sin esquema'}."
        )

    required_fields: dict[str, str | None] = {
        "usuario": parsed_url.username,
        "contraseña": parsed_url.password,
        "host": parsed_url.hostname,
        "base_de_datos": parsed_url.path.lstrip("/") if parsed_url.path else None,
    }

    missing_fields: list[str] = []

    for field_name, field_value in required_fields.items():
        if field_value is None or str(field_value).strip() == "":
            missing_fields.append(field_name)

    if missing_fields:
        raise ValueError(
            "DATABASE_URL está incompleta. Faltan campos: "
            + ", ".join(missing_fields)
            + "."
        )

    host = parsed_url.hostname or ""

    if should_require_neon_host() and not host.endswith(NEON_HOST_SUFFIX):
        raise ValueError(
            "El host no parece pertenecer a Neon. Para este proyecto debe terminar "
            f"en {NEON_HOST_SUFFIX}. Host detectado: {host}."
        )

    if "sslmode=require" not in normalized_url:
        separator = "&" if parsed_url.query else "?"
        normalized_url = f"{normalized_url}{separator}sslmode=require"

    return normalized_url


def mask_database_url(database_url: str) -> str:
    """
    Genera una versión segura de DATABASE_URL ocultando la contraseña.

    Args:
        database_url: Cadena de conexión PostgreSQL.

    Returns:
        Cadena enmascarada, apta para consola o logs.
    """
    parsed_url = urlparse(normalize_database_url(database_url))
    username = parsed_url.username or ""
    hostname = parsed_url.hostname or ""
    port = f":{parsed_url.port}" if parsed_url.port else ""
    database_name = parsed_url.path or ""

    safe_netloc = f"{username}:***@{hostname}{port}"
    safe_parts = (
        parsed_url.scheme,
        safe_netloc,
        database_name,
        "",
        parsed_url.query,
        "",
    )

    return urlunparse(safe_parts)


def get_database_url() -> str:
    """
    Obtiene y valida DATABASE_URL desde variables de entorno.

    Returns:
        Cadena de conexión PostgreSQL validada y compatible con SQLAlchemy.

    Raises:
        ValueError: Si DATABASE_URL no está definida o no es válida.
    """
    load_environment()
    database_url = os.getenv("DATABASE_URL", "").strip()

    if not database_url:
        raise ValueError(
            "DATABASE_URL no está definida. Copia .env.example como .env "
            "y agrega tu cadena real de PostgreSQL/Neon."
        )

    validated_url = validate_database_url(database_url)
    LOGGER.info("DATABASE_URL validada: %s", mask_database_url(validated_url))

    return validated_url


def get_database_url_summary() -> dict[str, str | bool]:
    """
    Devuelve un resumen seguro de la conexión para diagnóstico.

    Returns:
        Diccionario sin contraseña con esquema, usuario, host, base de datos y flags.
    """
    database_url = get_database_url()
    parsed_url = urlparse(database_url)
    host = parsed_url.hostname or ""

    return {
        "scheme": parsed_url.scheme,
        "user": parsed_url.username or "",
        "host": host,
        "database": parsed_url.path.lstrip("/"),
        "is_neon_host": host.endswith(NEON_HOST_SUFFIX),
        "contains_placeholder": contains_placeholder(database_url),
        "has_sslmode_require": "sslmode=require" in database_url,
    }
