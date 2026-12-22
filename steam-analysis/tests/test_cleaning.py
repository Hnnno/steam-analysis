import sqlite3

import pandas as pd

from steam_analysis.cleaning import clean_steam_dataframe, write_games_db
from steam_analysis.db import database_has_games_table
from steam_analysis.paths import ensure_output_dirs


def test_clean_drops_rows_without_name_or_genres(raw_games):
    cleaned = clean_steam_dataframe(raw_games)
    assert "Tiny Ratings" in set(cleaned["name"])
    assert cleaned["name"].isna().sum() == 0
    assert 40 not in set(cleaned["appid"])


def test_playtime_is_converted_from_minutes_to_hours(raw_games):
    cleaned = clean_steam_dataframe(raw_games)
    alpha = cleaned.loc[cleaned["appid"] == 10].iloc[0]
    assert alpha["average_playtime"] == 10.0
    assert alpha["median_playtime"] == 5.0


def test_horas_por_dolar_uses_hours(raw_games):
    cleaned = clean_steam_dataframe(raw_games)
    alpha = cleaned.loc[cleaned["appid"] == 10].iloc[0]
    assert alpha["horas_por_dolar"] == 1.0
    free = cleaned.loc[cleaned["appid"] == 30].iloc[0]
    assert pd.isna(free["horas_por_dolar"])


def test_review_score_requires_minimum_ratings(raw_games):
    cleaned = clean_steam_dataframe(raw_games)
    tiny = cleaned.loc[cleaned["appid"] == 50].iloc[0]
    assert pd.isna(tiny["review_score"])
    alpha = cleaned.loc[cleaned["appid"] == 10].iloc[0]
    assert alpha["review_score"] == 80.0


def test_write_games_db_creates_table(tmp_path, clean_games):
    db_path = tmp_path / "nested" / "steam.db"
    write_games_db(clean_games, db_path)
    assert database_has_games_table(db_path)
    with sqlite3.connect(db_path) as conn:
        count = conn.execute("SELECT COUNT(*) FROM games").fetchone()[0]
    assert count == len(clean_games)


def test_missing_database_is_detected(tmp_path):
    missing = tmp_path / "nope.db"
    assert database_has_games_table(missing) is False

    empty = tmp_path / "empty.db"
    sqlite3.connect(empty).close()
    assert database_has_games_table(empty) is False


def test_ensure_output_dirs_creates_folders(tmp_path, monkeypatch):
    raw = tmp_path / "data" / "raw"
    clean = tmp_path / "data" / "clean"
    img = tmp_path / "img"
    monkeypatch.setattr("steam_analysis.paths.DATA_RAW", raw)
    monkeypatch.setattr("steam_analysis.paths.DATA_CLEAN", clean)
    monkeypatch.setattr("steam_analysis.paths.IMG_DIR", img)
    ensure_output_dirs()
    assert raw.is_dir()
    assert clean.is_dir()
    assert img.is_dir()
