"""Acceso a SQLite y comprobaciones de la base del dashboard."""

from __future__ import annotations

import math
import sqlite3
from pathlib import Path

import pandas as pd

from steam_analysis.paths import DB_PATH

GAMES_TABLE = "games"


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


def _ceil_bound(value: float) -> int:
    if pd.isna(value) or value < 1:
        return 1
    return max(1, math.ceil(float(value)))


def price_bounds(df: pd.DataFrame) -> tuple[int, int]:
    if df.empty or "price" not in df.columns or df["price"].dropna().empty:
        return 0, 1
    maximum = _ceil_bound(pd.to_numeric(df["price"], errors="coerce").max())
    return 0, maximum


def playtime_bounds(df: pd.DataFrame) -> tuple[int, int]:
    if df.empty or "average_playtime" not in df.columns or df["average_playtime"].dropna().empty:
        return 0, 1
    maximum = _ceil_bound(pd.to_numeric(df["average_playtime"], errors="coerce").max())
    return 0, maximum


def year_bounds(df: pd.DataFrame) -> list[int]:
    if df.empty or "release_year" not in df.columns:
        return []
    years = pd.to_numeric(df["release_year"], errors="coerce").dropna().astype(int)
    if years.empty:
        return []
    return list(range(int(years.min()), int(years.max()) + 1))
