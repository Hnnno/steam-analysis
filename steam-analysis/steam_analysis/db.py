"""Acceso a SQLite y comprobaciones de la base del dashboard."""

from __future__ import annotations

import math
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from steam_analysis.paths import DB_PATH

GAMES_TABLE = "games"
# Ventana amplia para el slider de años: cubre el catálogo real y descarta valores absurdos.
MIN_RELEASE_YEAR = 1970
MAX_RELEASE_YEAR = 2100


def database_has_games_table(db_path: Path | str = DB_PATH) -> bool:
    path = Path(db_path)
    if not path.exists() or path.stat().st_size == 0:
        return False
    try:
        with sqlite3.connect(path) as conn:
            row = conn.execute(
                "SELECT name FROM sqlite_master WHERE type = ? AND name = ?",
                ("table", GAMES_TABLE),
            ).fetchone()
            return row is not None
    except sqlite3.Error:
        return False


def query(
    sql: str,
    params: list | tuple | None = None,
    db_path: Path | str = DB_PATH,
) -> pd.DataFrame:
    with sqlite3.connect(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def load_games(db_path: Path | str = DB_PATH) -> pd.DataFrame:
    return query("SELECT * FROM games", db_path=db_path)


def _finite_numeric(series: pd.Series) -> pd.Series:
    """Convierte a número y descarta NaN e infinitos, que romperían los sliders."""
    values = pd.to_numeric(series, errors="coerce")
    return values[np.isfinite(values)]


def _ceil_bound(value: float) -> int:
    if pd.isna(value) or not np.isfinite(value) or value < 1:
        return 1
    return max(1, math.ceil(float(value)))


def price_bounds(df: pd.DataFrame) -> tuple[int, int]:
    if df.empty or "price" not in df.columns:
        return 0, 1
    finite = _finite_numeric(df["price"])
    if finite.empty:
        return 0, 1
    return 0, _ceil_bound(finite.max())


def playtime_bounds(df: pd.DataFrame) -> tuple[int, int]:
    if df.empty or "average_playtime" not in df.columns:
        return 0, 1
    finite = _finite_numeric(df["average_playtime"])
    if finite.empty:
        return 0, 1
    return 0, _ceil_bound(finite.max())


def year_bounds(df: pd.DataFrame) -> list[int]:
    if df.empty or "release_year" not in df.columns:
        return []
    years = _finite_numeric(df["release_year"])
    years = years[(years >= MIN_RELEASE_YEAR) & (years <= MAX_RELEASE_YEAR)]
    if years.empty:
        return []
    years = years.astype(int)
    return list(range(int(years.min()), int(years.max()) + 1))
