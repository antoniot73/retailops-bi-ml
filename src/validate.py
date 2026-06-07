"""
Validaciones pre-carga del pipeline RetailOps BI.

El módulo ejecuta controles mínimos antes de cargar PostgreSQL. Las reglas
críticas detienen el pipeline; las advertencias se registran y continúan.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class ValidationResult:
    """
    Resultado individual de validación.

    Attributes:
        check_name: Nombre técnico del control.
        severity: critical, warning o info.
        value: Valor calculado.
        status: PASS, FAIL, REVIEW o INFO.
        message: Descripción breve.
    """

    check_name: str
    severity: str
    value: float
    status: str
    message: str


def build_validation_result(
    check_name: str,
    severity: str,
    value: float,
    fail_when_positive: bool,
    message: str,
) -> ValidationResult:
    """
    Construye un resultado de validación con una regla simple.

    Args:
        check_name: Nombre del control.
        severity: Nivel de severidad.
        value: Valor observado.
        fail_when_positive: Si True, valores positivos implican FAIL/REVIEW.
        message: Descripción.

    Returns:
        ValidationResult.
    """
    if severity == "info":
        status = "INFO"
    elif fail_when_positive and value > 0:
        status = "FAIL" if severity == "critical" else "REVIEW"
    else:
        status = "PASS"

    return ValidationResult(
        check_name=check_name,
        severity=severity,
        value=float(value),
        status=status,
        message=message,
    )


def count_duplicate_keys(dataframe: pd.DataFrame, columns: list[str]) -> int:
    """
    Cuenta duplicados para una llave compuesta.

    Args:
        dataframe: DataFrame a revisar.
        columns: Columnas que componen la llave.

    Returns:
        Número de filas duplicadas por la llave.
    """
    if not all(column in dataframe.columns for column in columns):
        return -1

    return int(dataframe.duplicated(subset=columns).sum())


def validate_duplicate_keys(tables: dict[str, pd.DataFrame]) -> list[ValidationResult]:
    """
    Valida duplicados de llaves críticas del MVP.

    Args:
        tables: Diccionario de tablas transformadas.

    Returns:
        Lista de resultados.
    """
    checks = {
        "orders_duplicate_order_id": ("orders", ["order_id"]),
        "customers_duplicate_customer_id": ("customers", ["customer_id"]),
        "products_duplicate_product_id": ("products", ["product_id"]),
        "sellers_duplicate_seller_id": ("sellers", ["seller_id"]),
        "order_items_duplicate_order_item": ("order_items", ["order_id", "order_item_id"]),
        "payments_duplicate_payment_sequence": ("payments", ["order_id", "payment_sequential"]),
    }

    results: list[ValidationResult] = []

    for check_name, (table_key, columns) in checks.items():
        value = count_duplicate_keys(tables[table_key], columns)
        results.append(
            build_validation_result(
                check_name=check_name,
                severity="critical",
                value=value,
                fail_when_positive=True,
                message=f"Duplicados en llave {table_key}.{columns}",
            )
        )

    return results


def validate_non_negative_values(tables: dict[str, pd.DataFrame]) -> list[ValidationResult]:
    """
    Valida que importes monetarios no sean negativos.

    Args:
        tables: Diccionario de tablas transformadas.

    Returns:
        Lista de resultados.
    """
    checks = [
        ("negative_prices", "order_items", "price"),
        ("negative_freight", "order_items", "freight_value"),
        ("negative_payments", "payments", "payment_value"),
    ]

    results: list[ValidationResult] = []

    for check_name, table_key, column in checks:
        dataframe = tables[table_key]
        value = int((pd.to_numeric(dataframe[column], errors="coerce") < 0).sum())
        results.append(
            build_validation_result(
                check_name=check_name,
                severity="critical",
                value=value,
                fail_when_positive=True,
                message=f"Valores negativos en {table_key}.{column}",
            )
        )

    return results


def validate_referential_integrity(tables: dict[str, pd.DataFrame]) -> list[ValidationResult]:
    """
    Valida integridad referencial básica entre tablas del MVP.

    Args:
        tables: Diccionario de tablas transformadas.

    Returns:
        Lista de resultados.
    """
    orders = tables["orders"]
    order_items = tables["order_items"]
    payments = tables["payments"]
    customers = tables["customers"]
    products = tables["products"]
    sellers = tables["sellers"]

    order_ids = set(orders["order_id"].dropna())
    item_order_ids = set(order_items["order_id"].dropna())
    payment_order_ids = set(payments["order_id"].dropna())
    customer_ids = set(customers["customer_id"].dropna())
    product_ids = set(products["product_id"].dropna())
    seller_ids = set(sellers["seller_id"].dropna())

    checks = [
        (
            "orders_without_items",
            "warning",
            len(order_ids - item_order_ids),
            "Órdenes sin registros de items",
        ),
        (
            "items_without_order",
            "critical",
            len(item_order_ids - order_ids),
            "Items sin orden asociada",
        ),
        (
            "orders_without_payment",
            "warning",
            len(order_ids - payment_order_ids),
            "Órdenes sin pago asociado",
        ),
        (
            "payments_without_order",
            "critical",
            len(payment_order_ids - order_ids),
            "Pagos sin orden asociada",
        ),
        (
            "orders_without_customer",
            "critical",
            int((~orders["customer_id"].isin(customer_ids)).sum()),
            "Órdenes sin customer_id válido",
        ),
        (
            "items_without_product",
            "critical",
            int((~order_items["product_id"].isin(product_ids)).sum()),
            "Items sin product_id válido",
        ),
        (
            "items_without_seller",
            "critical",
            int((~order_items["seller_id"].isin(seller_ids)).sum()),
            "Items sin seller_id válido",
        ),
    ]

    return [
        build_validation_result(
            check_name=check_name,
            severity=severity,
            value=float(value),
            fail_when_positive=True,
            message=message,
        )
        for check_name, severity, value, message in checks
    ]


def validate_temporal_consistency(tables: dict[str, pd.DataFrame]) -> list[ValidationResult]:
    """
    Valida reglas temporales de órdenes.

    Args:
        tables: Diccionario de tablas transformadas.

    Returns:
        Lista de resultados.
    """
    orders = tables["orders"].copy()

    delivered_without_date = int(
        (
            (orders["order_status"] == "delivered")
            & orders["order_delivered_customer_date"].isna()
        ).sum()
    )

    delivered_before_purchase = int(
        (
            orders["order_delivered_customer_date"].notna()
            & orders["order_purchase_timestamp"].notna()
            & (
                orders["order_delivered_customer_date"]
                < orders["order_purchase_timestamp"]
            )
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
            & (
                orders["order_delivered_customer_date"]
                < orders["order_delivered_carrier_date"]
            )
        ).sum()
    )

    valid_delivered = orders[
        (orders["order_status"] == "delivered")
        & orders["order_delivered_customer_date"].notna()
        & orders["order_estimated_delivery_date"].notna()
    ]

    if len(valid_delivered) > 0:
        late_delivery_rate = round(
            100.0
            * (
                valid_delivered["order_delivered_customer_date"]
                > valid_delivered["order_estimated_delivery_date"]
            ).mean(),
            2,
        )
    else:
        late_delivery_rate = 0.0

    return [
        build_validation_result(
            "delivered_orders_without_delivery_date",
            "warning",
            delivered_without_date,
            True,
            "Pedidos entregados sin fecha real de entrega",
        ),
        build_validation_result(
            "delivered_before_purchase",
            "critical",
            delivered_before_purchase,
            True,
            "Entregas antes de la fecha de compra",
        ),
        build_validation_result(
            "carrier_before_approval",
            "warning",
            carrier_before_approval,
            True,
            "Fecha de envío al transportista anterior a aprobación",
        ),
        build_validation_result(
            "delivered_before_carrier",
            "warning",
            delivered_before_carrier,
            True,
            "Fecha de entrega al cliente anterior a salida al transportista",
        ),
        build_validation_result(
            "late_delivery_rate_percent",
            "info",
            late_delivery_rate,
            False,
            "Tasa de entrega tardía sobre pedidos entregados válidos",
        ),
    ]


def validate_product_category_quality(tables: dict[str, pd.DataFrame]) -> list[ValidationResult]:
    """
    Valida calidad de categorías de producto.

    Args:
        tables: Diccionario de tablas transformadas.

    Returns:
        Lista de resultados.
    """
    products = tables["products"]
    missing_categories = int(products["product_category_name"].isna().sum())

    return [
        build_validation_result(
            "products_without_category",
            "warning",
            missing_categories,
            True,
            "Productos sin categoría; se imputarán como unknown en analytics",
        )
    ]


def run_preload_validations(
    tables: dict[str, pd.DataFrame],
    logger: logging.Logger,
) -> list[ValidationResult]:
    """
    Ejecuta todas las validaciones pre-carga.

    Args:
        tables: Diccionario de tablas transformadas.
        logger: Logger del proyecto.

    Returns:
        Lista consolidada de resultados.

    Raises:
        ValueError: Si alguna validación crítica falla.
    """
    validators = [
        validate_duplicate_keys,
        validate_non_negative_values,
        validate_referential_integrity,
        validate_temporal_consistency,
        validate_product_category_quality,
    ]

    results: list[ValidationResult] = []

    for validator in validators:
        logger.info("Ejecutando validación pre-carga: %s", validator.__name__)
        results.extend(validator(tables))

    critical_failures = [
        result for result in results
        if result.severity == "critical" and result.status == "FAIL"
    ]

    for result in results:
        logger.info(
            "Validación %-45s | severity=%s | status=%s | value=%.2f",
            result.check_name,
            result.severity,
            result.status,
            result.value,
        )

    if critical_failures:
        failure_names = ", ".join(result.check_name for result in critical_failures)
        raise ValueError(f"Existen validaciones críticas fallidas: {failure_names}")

    return results


def print_validation_report(results: list[ValidationResult]) -> None:
    """
    Imprime reporte de validaciones en consola.

    Args:
        results: Lista de resultados.

    Returns:
        None.
    """
    print("\n" + "=" * 72)
    print("RETAILOPS BI - VALIDACIONES PRE-CARGA")
    print("=" * 72)

    for result in results:
        print(
            f"{result.status:<7} {result.severity:<9} "
            f"{result.check_name:<45} valor={result.value:.2f}"
        )

    print("=" * 72)
