"""Separación de campos multivalor de Steam (géneros, desarrolladoras)."""

from __future__ import annotations

import pandas as pd

MULTI_VALUE_SEP = ";"


def split_multi_value(value: object, sep: str = MULTI_VALUE_SEP) -> list[str]:
    """Parte un string `A;B;C` en tokens limpios. Nulos y vacíos dan lista vacía."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return []
    if pd.isna(value):
        return []
    text = str(value).strip()
    if not text:
        return []
    return [part.strip() for part in text.split(sep) if part.strip()]


def unique_tokens(series: pd.Series, sep: str = MULTI_VALUE_SEP) -> list[str]:
    """Lista ordenada de tokens únicos presentes en una columna multivalor."""
    tokens: set[str] = set()
    for value in series.dropna():
        tokens.update(split_multi_value(value, sep=sep))
    return sorted(tokens)


def explode_column(
    df: pd.DataFrame,
    column: str,
    sep: str = MULTI_VALUE_SEP,
    output_column: str | None = None,
) -> pd.DataFrame:
    """Explota una columna `A;B` a una fila por token."""
    target = output_column or column
    exploded = df.copy()
    exploded[target] = exploded[column].apply(lambda value: split_multi_value(value, sep=sep))
    exploded = exploded.explode(target, ignore_index=True)
    exploded = exploded[exploded[target].notna() & (exploded[target] != "")]
    return exploded.reset_index(drop=True)


def contains_any_token(
    series: pd.Series,
    selected: list[str] | tuple[str, ...],
    sep: str = MULTI_VALUE_SEP,
) -> pd.Series:
    """True si la fila contiene al menos uno de los tokens seleccionados."""
    wanted = {token.strip() for token in selected if str(token).strip()}
    if not wanted:
        return pd.Series(True, index=series.index, dtype=bool)
    mask = series.map(lambda value: bool(wanted.intersection(split_multi_value(value, sep=sep))))
    return mask.astype(bool)


def contains_token(
    series: pd.Series,
    token: str,
    sep: str = MULTI_VALUE_SEP,
) -> pd.Series:
    """True si la fila contiene el token exacto."""
    needle = token.strip()
    if not needle:
        return pd.Series(True, index=series.index, dtype=bool)
    mask = series.map(lambda value: needle in split_multi_value(value, sep=sep))
    return mask.astype(bool)
