"""
Funciones de graficación Plotly para RetailOps BI.

Cada función recibe un DataFrame y devuelve una figura Plotly. Las funciones
validan columnas mínimas para evitar fallos silenciosos en el dashboard.
"""

from __future__ import annotations

from typing import Any

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def validate_columns(df: pd.DataFrame, required_columns: list[str]) -> None:
    """
    Valida que un DataFrame contenga columnas requeridas.

    Args:
        df: DataFrame a validar.
        required_columns: Lista de columnas necesarias.

    Raises:
        ValueError: Si falta alguna columna.
    """
    missing_columns: list[str] = []

    for column in required_columns:
        if column not in df.columns:
            missing_columns.append(column)

    if missing_columns:
        raise ValueError(f"Faltan columnas para graficar: {missing_columns}")


def create_line_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    labels: dict[str, str] | None = None,
) -> go.Figure:
    """
    Crea una gráfica de línea.

    Args:
        df: Datos de entrada.
        x: Columna del eje X.
        y: Columna del eje Y.
        title: Título de la gráfica.
        labels: Etiquetas amigables.

    Returns:
        Figura Plotly.
    """
    validate_columns(df, [x, y])

    fig = px.line(df, x=x, y=y, markers=True, title=title, labels=labels)
    fig.update_layout(hovermode="x unified")
    return fig


def create_bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    orientation: str = "v",
    labels: dict[str, str] | None = None,
) -> go.Figure:
    """
    Crea una gráfica de barras.

    Args:
        df: Datos de entrada.
        x: Columna del eje X.
        y: Columna del eje Y.
        title: Título de la gráfica.
        orientation: Orientación de barras, 'v' u 'h'.
        labels: Etiquetas amigables.

    Returns:
        Figura Plotly.
    """
    validate_columns(df, [x, y])

    if orientation == "h":
        fig = px.bar(df, x=y, y=x, orientation="h", title=title, labels=labels)
    else:
        fig = px.bar(df, x=x, y=y, title=title, labels=labels)

    fig.update_layout(yaxis={"categoryorder": "total ascending"} if orientation == "h" else {})
    return fig


def create_histogram(
    df: pd.DataFrame,
    x: str,
    title: str,
    nbins: int = 50,
    labels: dict[str, str] | None = None,
) -> go.Figure:
    """
    Crea un histograma.

    Args:
        df: Datos de entrada.
        x: Columna numérica.
        title: Título.
        nbins: Número de bins.
        labels: Etiquetas amigables.

    Returns:
        Figura Plotly.
    """
    validate_columns(df, [x])
    return px.histogram(df, x=x, nbins=nbins, title=title, labels=labels)


def create_boxplot(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    labels: dict[str, str] | None = None,
) -> go.Figure:
    """
    Crea un boxplot.

    Args:
        df: Datos de entrada.
        x: Columna categórica.
        y: Columna numérica.
        title: Título.
        labels: Etiquetas amigables.

    Returns:
        Figura Plotly.
    """
    validate_columns(df, [x, y])
    return px.box(df, x=x, y=y, title=title, labels=labels)


def create_scatterplot(
    df: pd.DataFrame,
    x: str,
    y: str,
    title: str,
    labels: dict[str, str] | None = None,
    hover_data: list[str] | None = None,
) -> go.Figure:
    """
    Crea una gráfica de dispersión.

    Args:
        df: Datos de entrada.
        x: Columna del eje X.
        y: Columna del eje Y.
        title: Título.
        labels: Etiquetas amigables.
        hover_data: Columnas adicionales para tooltip.

    Returns:
        Figura Plotly.
    """
    validate_columns(df, [x, y])
    return px.scatter(df, x=x, y=y, title=title, labels=labels, hover_data=hover_data)


def create_empty_figure(message: str) -> go.Figure:
    """
    Crea una figura vacía con anotación.

    Args:
        message: Texto a mostrar.

    Returns:
        Figura Plotly vacía.
    """
    fig = go.Figure()
    fig.add_annotation(
        text=message,
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.5,
        showarrow=False,
    )
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig
