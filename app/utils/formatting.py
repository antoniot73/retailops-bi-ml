"""
Funciones de formato para métricas del dashboard RetailOps BI.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any


def _safe_float(value: Any, default: float = 0.0) -> float:
    """
    Convierte un valor a float de forma segura.

    Args:
        value: Valor de entrada.
        default: Valor por defecto si la conversión falla.

    Returns:
        Valor float.
    """
    if value is None:
        return default

    try:
        return float(value)
    except (TypeError, ValueError, ArithmeticError):
        return default


def format_currency(value: Any, symbol: str = "R$") -> str:
    """
    Formatea un valor monetario.

    Args:
        value: Número a formatear.
        symbol: Símbolo monetario.

    Returns:
        Cadena formateada.
    """
    number = _safe_float(value)
    return f"{symbol} {number:,.2f}"


def format_integer(value: Any) -> str:
    """
    Formatea un entero con separador de miles.

    Args:
        value: Número a formatear.

    Returns:
        Cadena formateada.
    """
    number = _safe_float(value)
    return f"{number:,.0f}"


def format_decimal(value: Any, digits: int = 2) -> str:
    """
    Formatea un decimal.

    Args:
        value: Número a formatear.
        digits: Decimales a mostrar.

    Returns:
        Cadena formateada.
    """
    number = _safe_float(value)
    return f"{number:,.{digits}f}"


def format_percent(value: Any, digits: int = 2) -> str:
    """
    Formatea una proporción como porcentaje.

    Args:
        value: Valor decimal entre 0 y 1.
        digits: Decimales a mostrar.

    Returns:
        Cadena porcentual.
    """
    number = _safe_float(value)
    return f"{number * 100:.{digits}f}%"
