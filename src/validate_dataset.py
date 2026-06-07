"""
Validaciones iniciales de calidad de datos para el dataset Olist.

El módulo ejecuta controles de integridad, valores monetarios, fechas,
duplicados y relaciones entre tablas del MVP.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import pandas as pd

from config import EXPECTED_FILES, MVP_FILES
from profile_dataset import read_csv_from_zip, validate_expected_files


def build_result(
    check_name: str,
    severity: str,
    value: int | float | str,
    passed: bool,
    details: str,
) -> dict[str, Any]:
    """
    Construye un resultado estándar de validación.

    Args:
        check_name: Nombre del control.
        severity: Nivel de severidad: info, warning o critical.
        value: Valor observado.
        passed: Indica si el control pasó.
        details: Detalle interpretativo del control.

    Returns:
        Diccionario normalizado del resultado.
    """
    status = "PASS" if passed else "REVIEW"

    return {
        "check_name": check_name,
        "severity": severity,
        "status": status,
        "value": value,
        "details": details,
    }


def load_mvp_tables(zip_path: Path, logger: logging.Logger) -> dict[str, pd.DataFrame]:
    """
    Carga las tablas necesarias para el MVP.

    Args:
        zip_path: Ruta del archivo ZIP.
        logger: Logger configurado.

    Returns:
        Diccionario nombre lógico -> DataFrame.
    """
    validate_expected_files(zip_path, MVP_FILES)
    tables: dict[str, pd.DataFrame] = {}

    for logical_name, member_name in MVP_FILES.items():
        logger.info("Cargando tabla MVP para validación: %s", logical_name)
        tables[logical_name] = read_csv_from_zip(zip_path, member_name)

    return tables


def validate_duplicate_keys(tables: dict[str, pd.DataFrame]) -> list[dict[str, Any]]:
    """
    Valida duplicados en llaves principales candidatas.

    Args:
        tables: Diccionario de DataFrames del MVP.

    Returns:
        Lista de resultados de validación.
    """
    checks: list[tuple[str, str, list[str]]] = [
        ("orders_duplicate_order_id", "orders", ["order_id"]),
        ("customers_duplicate_customer_id", "customers", ["customer_id"]),
        ("products_duplicate_product_id", "products", ["product_id"]),
        ("sellers_duplicate_seller_id", "sellers", ["seller_id"]),
        (
            "order_items_duplicate_order_item",
            "order_items",
            ["order_id", "order_item_id"],
        ),
        (
            "payments_duplicate_payment_sequence",
            "payments",
            ["order_id", "payment_sequential"],
        ),
    ]

    results: list[dict[str, Any]] = []

    for check_name, table_name, key_columns in checks:
        dataframe = tables[table_name]
        missing_columns = [column for column in key_columns if column not in dataframe.columns]

        if missing_columns:
            results.append(
                build_result(
                    check_name,
                    "critical",
                    "columnas faltantes",
                    False,
                    f"Faltan columnas: {missing_columns}",
                )
            )
            continue

        duplicates = int(dataframe.duplicated(subset=key_columns).sum())
        results.append(
            build_result(
                check_name,
                "critical",
                duplicates,
                duplicates == 0,
                f"Duplicados detectados con llave {key_columns}",
            )
        )

    return results


def validate_non_negative_values(tables: dict[str, pd.DataFrame]) -> list[dict[str, Any]]:
    """
    Valida que variables monetarias no tengan valores negativos.

    Args:
        tables: Diccionario de DataFrames del MVP.

    Returns:
        Lista de resultados de validación.
    """
    checks: list[tuple[str, str, str]] = [
        ("negative_prices", "order_items", "price"),
        ("negative_freight", "order_items", "freight_value"),
        ("negative_payments", "payments", "payment_value"),
    ]

    results: list[dict[str, Any]] = []

    for check_name, table_name, column_name in checks:
        dataframe = tables[table_name]

        if column_name not in dataframe.columns:
            results.append(
                build_result(
                    check_name,
                    "critical",
                    "columna faltante",
                    False,
                    f"No existe la columna {column_name}",
                )
            )
            continue

        numeric_values = pd.to_numeric(dataframe[column_name], errors="coerce")
        negative_count = int((numeric_values < 0).sum())

        results.append(
            build_result(
                check_name,
                "critical",
                negative_count,
                negative_count == 0,
                f"Valores negativos en {table_name}.{column_name}",
            )
        )

    return results


def validate_referential_integrity(tables: dict[str, pd.DataFrame]) -> list[dict[str, Any]]:
    """
    Valida relaciones básicas entre tablas.

    Args:
        tables: Diccionario de DataFrames del MVP.

    Returns:
        Lista de resultados de validación.
    """
    orders = tables["orders"]
    items = tables["order_items"]
    payments = tables["payments"]
    customers = tables["customers"]
    products = tables["products"]
    sellers = tables["sellers"]

    order_ids = set(orders["order_id"].dropna())
    item_order_ids = set(items["order_id"].dropna())
    payment_order_ids = set(payments["order_id"].dropna())
    customer_ids = set(customers["customer_id"].dropna())
    order_customer_ids = set(orders["customer_id"].dropna())
    product_ids = set(products["product_id"].dropna())
    item_product_ids = set(items["product_id"].dropna())
    seller_ids = set(sellers["seller_id"].dropna())
    item_seller_ids = set(items["seller_id"].dropna())

    results = [
        build_result(
            "orders_without_items",
            "warning",
            len(order_ids - item_order_ids),
            len(order_ids - item_order_ids) == 0,
            "Órdenes que no tienen registros en order_items.",
        ),
        build_result(
            "items_without_order",
            "critical",
            len(item_order_ids - order_ids),
            len(item_order_ids - order_ids) == 0,
            "order_id en items sin correspondencia en orders.",
        ),
        build_result(
            "orders_without_payment",
            "warning",
            len(order_ids - payment_order_ids),
            len(order_ids - payment_order_ids) == 0,
            "Órdenes sin registros en payments.",
        ),
        build_result(
            "payments_without_order",
            "critical",
            len(payment_order_ids - order_ids),
            len(payment_order_ids - order_ids) == 0,
            "order_id en payments sin correspondencia en orders.",
        ),
        build_result(
            "orders_without_customer",
            "critical",
            len(order_customer_ids - customer_ids),
            len(order_customer_ids - customer_ids) == 0,
            "customer_id en orders sin correspondencia en customers.",
        ),
        build_result(
            "items_without_product",
            "critical",
            len(item_product_ids - product_ids),
            len(item_product_ids - product_ids) == 0,
            "product_id en items sin correspondencia en products.",
        ),
        build_result(
            "items_without_seller",
            "critical",
            len(item_seller_ids - seller_ids),
            len(item_seller_ids - seller_ids) == 0,
            "seller_id en items sin correspondencia en sellers.",
        ),
    ]

    return results


def validate_temporal_consistency(tables: dict[str, pd.DataFrame]) -> list[dict[str, Any]]:
    """
    Valida coherencia temporal básica en órdenes.

    Args:
        tables: Diccionario de DataFrames del MVP.

    Returns:
        Lista de resultados de validación.
    """
    orders = tables["orders"].copy()

    date_columns = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]

    for column in date_columns:
        if column in orders.columns:
            orders[column] = pd.to_datetime(orders[column], errors="coerce")

    delivered_mask = orders["order_status"].eq("delivered")
    delivered_without_customer_date = int(
        (delivered_mask & orders["order_delivered_customer_date"].isna()).sum()
    )

    delivered_before_purchase = int(
        (
            orders["order_delivered_customer_date"].notna()
            & orders["order_purchase_timestamp"].notna()
            & (orders["order_delivered_customer_date"] < orders["order_purchase_timestamp"])
        ).sum()
    )

    carrier_before_approval = int(
        (
            orders["order_delivered_carrier_date"].notna()
            & orders["order_approved_at"].notna()
            & (orders["order_delivered_carrier_date"] < orders["order_approved_at"])
        ).sum()
    )

    delivered_before_carrier = int(
        (
            orders["order_delivered_customer_date"].notna()
            & orders["order_delivered_carrier_date"].notna()
            & (orders["order_delivered_customer_date"] < orders["order_delivered_carrier_date"])
        ).sum()
    )

    valid_delivered = orders[
        delivered_mask
        & orders["order_delivered_customer_date"].notna()
        & orders["order_estimated_delivery_date"].notna()
    ]

    late_deliveries = int(
        (
            valid_delivered["order_delivered_customer_date"]
            > valid_delivered["order_estimated_delivery_date"]
        ).sum()
    )

    late_rate = (
        round((late_deliveries / len(valid_delivered)) * 100, 2)
        if len(valid_delivered) > 0
        else 0.0
    )

    return [
        build_result(
            "delivered_orders_without_delivery_date",
            "warning",
            delivered_without_customer_date,
            delivered_without_customer_date == 0,
            "Pedidos con status delivered pero sin fecha real de entrega.",
        ),
        build_result(
            "delivered_before_purchase",
            "critical",
            delivered_before_purchase,
            delivered_before_purchase == 0,
            "Entregas registradas antes de la compra.",
        ),
        build_result(
            "carrier_before_approval",
            "warning",
            carrier_before_approval,
            carrier_before_approval == 0,
            "Fechas de salida a transportista antes de aprobación.",
        ),
        build_result(
            "delivered_before_carrier",
            "warning",
            delivered_before_carrier,
            delivered_before_carrier == 0,
            "Fechas de entrega al cliente antes de salida a transportista.",
        ),
        build_result(
            "late_delivery_rate_percent",
            "info",
            late_rate,
            True,
            f"{late_deliveries} pedidos tardíos de {len(valid_delivered)} entregados válidos.",
        ),
    ]


def validate_product_category_quality(tables: dict[str, pd.DataFrame]) -> list[dict[str, Any]]:
    """
    Valida categorías de producto faltantes.

    Args:
        tables: Diccionario de DataFrames del MVP.

    Returns:
        Lista de resultados de validación.
    """
    products = tables["products"]

    if "product_category_name" not in products.columns:
        return [
            build_result(
                "products_without_category",
                "warning",
                "columna faltante",
                False,
                "No existe product_category_name en products.",
            )
        ]

    missing_categories = int(products["product_category_name"].isna().sum())

    return [
        build_result(
            "products_without_category",
            "warning",
            missing_categories,
            missing_categories == 0,
            "Productos sin categoría; se recomienda imputar como unknown.",
        )
    ]


def run_quality_checks(zip_path: Path, logger: logging.Logger) -> list[dict[str, Any]]:
    """
    Ejecuta todas las validaciones de calidad iniciales.

    Args:
        zip_path: Ruta del archivo ZIP.
        logger: Logger configurado.

    Returns:
        Lista consolidada de resultados de validación.
    """
    tables = load_mvp_tables(zip_path, logger)

    results: list[dict[str, Any]] = []
    validation_steps = [
        validate_duplicate_keys,
        validate_non_negative_values,
        validate_referential_integrity,
        validate_temporal_consistency,
        validate_product_category_quality,
    ]

    for validation_function in validation_steps:
        logger.info("Ejecutando validación: %s", validation_function.__name__)
        step_results = validation_function(tables)
        results.extend(step_results)

    return results


def write_quality_reports(
    results: list[dict[str, Any]],
    csv_path: Path,
    markdown_path: Path,
) -> None:
    """
    Escribe resultados de calidad en CSV y Markdown.

    Args:
        results: Resultados de validación.
        csv_path: Ruta de salida CSV.
        markdown_path: Ruta de salida Markdown.

    Returns:
        None.
    """
    dataframe = pd.DataFrame(results)
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    dataframe.to_csv(csv_path, index=False)

    markdown_lines = [
        "# Reporte inicial de calidad de datos",
        "",
        "| Control | Severidad | Estado | Valor | Detalle |",
        "|---|---|---|---:|---|",
    ]

    for result in results:
        markdown_lines.append(
            "| {check_name} | {severity} | {status} | {value} | {details} |".format(
                **result
            )
        )

    markdown_path.write_text("\n".join(markdown_lines), encoding="utf-8")


def print_quality_console_report(results: list[dict[str, Any]]) -> None:
    """
    Imprime resumen de validaciones en consola.

    Args:
        results: Lista de resultados de validación.

    Returns:
        None.
    """
    print("\n" + "=" * 72)
    print("RETAILOPS BI - VALIDACIONES INICIALES DE CALIDAD")
    print("=" * 72)

    for result in results:
        print(
            f"{result['status']:<7} "
            f"{result['severity']:<9} "
            f"{result['check_name']:<40} "
            f"valor={result['value']}"
        )

    print("=" * 72)
