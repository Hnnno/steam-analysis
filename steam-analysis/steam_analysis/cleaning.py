"""Limpieza del CSV de Steam y carga a SQLite."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from steam_analysis.metrics import add_derived_metrics, minutes_to_hours
from steam_analysis.paths import DB_PATH, RAW_CSV, ensure_output_dirs

SELECTED_COLUMNS = [
    "appid",
    "name",
    "developer",
    "publisher",
    "genres",
    "release_date",
    "price",
    "positive_ratings",
    "negative_ratings",
    "average_playtime",
    "median_playtime",
    "owners",
]

NUMERIC_COLUMNS = [
    "price",
    "positive_ratings",
    "negative_ratings",
    "average_playtime",
    "median_playtime",
]


def select_columns(df: pd.DataFrame) -> pd.DataFrame:
    cols_ok = [column for column in SELECTED_COLUMNS if column in df.columns]
    return df[cols_ok].copy()


def coerce_types(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for column in NUMERIC_COLUMNS:
        if column in out.columns:
            out[column] = pd.to_numeric(out[column], errors="coerce")
    if "release_date" in out.columns:
        out["release_year"] = pd.to_datetime(out["release_date"], errors="coerce").dt.year.astype(
            "Int64"
        )
    return out


def fill_and_filter(df: pd.DataFrame) -> pd.DataFrame:
    out = df.dropna(subset=["name", "genres"]).copy()
    out["price"] = out["price"].fillna(0.0)
    for column in ["average_playtime", "median_playtime", "positive_ratings", "negative_ratings"]:
        if column in out.columns:
            out[column] = out[column].fillna(0)
    return out


def convert_playtime_to_hours(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for column in ["average_playtime", "median_playtime"]:
        if column in out.columns:
            out[column] = minutes_to_hours(out[column]).fillna(0.0)
    return out


def clean_steam_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Pipeline completo: columnas, tipos, nulos, horas y métricas derivadas."""
    cleaned = select_columns(df)
    cleaned = coerce_types(cleaned)
    cleaned = fill_and_filter(cleaned)
    cleaned = convert_playtime_to_hours(cleaned)
    cleaned = add_derived_metrics(cleaned)
    return cleaned.reset_index(drop=True)


def load_raw_csv(csv_path: Path | str = RAW_CSV) -> pd.DataFrame:
    return pd.read_csv(csv_path, low_memory=False)


def write_games_db(df: pd.DataFrame, db_path: Path | str = DB_PATH) -> Path:
    ensure_output_dirs()
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as conn:
        df.to_sql("games", conn, if_exists="replace", index=False)
        conn.execute("CREATE INDEX IF NOT EXISTS idx_genres ON games(genres)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_price ON games(price)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_year ON games(release_year)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_appid ON games(appid)")
        conn.commit()
    return path


def clean_csv_to_db(
    csv_path: Path | str = RAW_CSV,
    db_path: Path | str = DB_PATH,
) -> pd.DataFrame:
    raw = load_raw_csv(csv_path)
    cleaned = clean_steam_dataframe(raw)
    write_games_db(cleaned, db_path)
    return cleaned
