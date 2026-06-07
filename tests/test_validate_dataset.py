"""
Pruebas iniciales de utilidades de validación.
"""

from __future__ import annotations

from validate_dataset import build_result


def test_build_result_pass_status() -> None:
    """
    Verifica que build_result asigne PASS cuando passed=True.
    """
    result = build_result("control", "info", 0, True, "detalle")
    assert result["status"] == "PASS"


def test_build_result_review_status() -> None:
    """
    Verifica que build_result asigne REVIEW cuando passed=False.
    """
    result = build_result("control", "warning", 10, False, "detalle")
    assert result["status"] == "REVIEW"
