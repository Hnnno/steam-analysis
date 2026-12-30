import sqlite3

import numpy as np
import pandas as pd
import pytest

from steam_analysis.cleaning import write_games_db
from steam_analysis.db import (
    _ceil_bound,
    database_has_games_table,
    load_games,
    playtime_bounds,
    price_bounds,
    query,
    year_bounds,
)


def test_database_has_games_table_rejects_missing_empty_and_invalid_files(tmp_path):
    missing = tmp_path / "missing.db"
    assert database_has_games_table(missing) is False

    empty = tmp_path / "empty.db"
    empty.write_bytes(b"")
    assert database_has_games_table(empty) is False

    not_sqlite = tmp_path / "notes.db"
    not_sqlite.write_text("esto no es una base SQLite", encoding="utf-8")
    assert database_has_games_table(not_sqlite) is False

    no_games = tmp_path / "other.db"
    with sqlite3.connect(no_games) as conn:
        conn.execute("CREATE TABLE other (id INTEGER)")
        conn.commit()
    assert database_has_games_table(no_games) is False


def test_query_and_load_games_read_temporary_database(tmp_path, clean_games):
    db_path = tmp_path / "steam.db"
    write_games_db(clean_games, db_path)

    assert database_has_games_table(db_path) is True
    loaded = load_games(db_path)
    assert len(loaded) == len(clean_games)
    assert set(loaded["appid"]) == set(clean_games["appid"])

    subset = query(
        "SELECT appid, name FROM games WHERE appid = ?",
        params=[10],
        db_path=db_path,
    )
    assert list(subset["appid"]) == [10]
    assert subset.iloc[0]["name"] == "Alpha Quest"


@pytest.mark.parametrize(
    ("frame", "expected"),
    [
        (pd.DataFrame(), (0, 1)),
        (pd.DataFrame({"other": [1.0]}), (0, 1)),
        (pd.DataFrame({"price": [np.nan, np.nan]}), (0, 1)),
        (pd.DataFrame({"price": ["free", "n/a"]}), (0, 1)),
        (pd.DataFrame({"price": ["10", "19.99"]}), (0, 20)),
        (pd.DataFrame({"price": [10.0, "abc", 19.99]}), (0, 20)),
        (pd.DataFrame({"price": [0.0, 19.99, 59.99]}), (0, 60)),
        (pd.DataFrame({"price": [10.0, np.inf]}), (0, 10)),
        (pd.DataFrame({"price": [np.inf, -np.inf]}), (0, 1)),
    ],
)
def test_price_bounds_edge_cases(frame, expected):
    assert price_bounds(frame) == expected


@pytest.mark.parametrize(
    ("frame", "expected"),
    [
        (pd.DataFrame(), (0, 1)),
        (pd.DataFrame({"other": [1.0]}), (0, 1)),
        (pd.DataFrame({"average_playtime": [np.nan, np.nan]}), (0, 1)),
        (pd.DataFrame({"average_playtime": ["long", "n/a"]}), (0, 1)),
        (pd.DataFrame({"average_playtime": ["1.2", "10.1"]}), (0, 11)),
        (pd.DataFrame({"average_playtime": [1.2, "xx", 10.1]}), (0, 11)),
        (pd.DataFrame({"average_playtime": [1.2, 10.1]}), (0, 11)),
        (pd.DataFrame({"average_playtime": [4.0, np.inf]}), (0, 4)),
        (pd.DataFrame({"average_playtime": [np.inf]}), (0, 1)),
    ],
)
def test_playtime_bounds_edge_cases(frame, expected):
    assert playtime_bounds(frame) == expected


@pytest.mark.parametrize(
    ("frame", "expected"),
    [
        (pd.DataFrame(), []),
        (pd.DataFrame({"other": [2015]}), []),
        (pd.DataFrame({"release_year": [np.nan, np.nan]}), []),
        (pd.DataFrame({"release_year": ["soon", "n/a"]}), []),
        (pd.DataFrame({"release_year": ["2015", "2017"]}), [2015, 2016, 2017]),
        (pd.DataFrame({"release_year": [2015, "nope", 2017]}), [2015, 2016, 2017]),
        (pd.DataFrame({"release_year": [2015.9, 2017.1]}), [2015, 2016, 2017]),
        (pd.DataFrame({"release_year": [2015.0, np.inf, 2016.0]}), [2015, 2016]),
        (pd.DataFrame({"release_year": [1, 1998, 2019, 9999]}), list(range(1998, 2020))),
        (pd.DataFrame({"release_year": [1, 9999, 1e20]}), []),
    ],
)
def test_year_bounds_edge_cases(frame, expected):
    assert year_bounds(frame) == expected


def test_ceil_bound_handles_missing_small_fractional_and_infinite_values():
    assert _ceil_bound(float("nan")) == 1
    assert _ceil_bound(0.2) == 1
    assert _ceil_bound(1) == 1
    assert _ceil_bound(1.1) == 2
    assert _ceil_bound(19.99) == 20
    assert _ceil_bound(float("inf")) == 1
    assert _ceil_bound(float("-inf")) == 1
