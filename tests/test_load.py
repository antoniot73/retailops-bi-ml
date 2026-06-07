"""
Pruebas básicas de configuración de tablas staging.
"""

from __future__ import annotations

from src.config import STAGING_TABLES


def test_staging_table_mapping_contains_mvp_tables() -> None:
    """
    Verifica que el mapeo staging contenga las siete tablas del MVP.
    """
    expected_keys = {
        "orders",
        "order_items",
        "customers",
        "products",
        "category_translation",
        "payments",
        "sellers",
    }

    assert expected_keys == set(STAGING_TABLES.keys())
