"""
Pruebas básicas de transformación para RetailOps BI.
"""

from __future__ import annotations

import pandas as pd

from src.transform import normalize_column_names, strip_text_columns


def test_normalize_column_names() -> None:
    """
    Valida normalización simple de nombres de columnas.
    """
    dataframe = pd.DataFrame({" Order_ID ": [1], "Price": [10]})
    output = normalize_column_names(dataframe)

    assert list(output.columns) == ["order_id", "price"]


def test_strip_text_columns() -> None:
    """
    Valida limpieza de espacios y conversión de cadenas vacías a NA.
    """
    dataframe = pd.DataFrame({"city": [" sao paulo ", ""], "value": [1, 2]})
    output = strip_text_columns(dataframe)

    assert output.loc[0, "city"] == "sao paulo"
    assert pd.isna(output.loc[1, "city"])
