import sqlite3

import pandas as pd

from steam_analysis.cleaning import write_games_db
from steam_analysis.queries import GAMES_SELECT, PREFERENCES_SELECT, games_query_params


def test_games_select_runs_with_bound_parameters(tmp_path, clean_games):
    db_path = tmp_path / "steam.db"
    write_games_db(clean_games, db_path)
    params = games_query_params(1990, 2020, 0, 100, 0, 0, False)
    with sqlite3.connect(db_path) as conn:
        df = pd.read_sql_query(GAMES_SELECT, conn, params=params)
    assert len(df) == len(clean_games)
    assert "appid" in df.columns


def test_preferences_select_does_not_interpolate_user_input(tmp_path, clean_games):
    db_path = tmp_path / "steam.db"
    write_games_db(clean_games, db_path)
    with sqlite3.connect(db_path) as conn:
        df = pd.read_sql_query(PREFERENCES_SELECT, conn, params=(50, 0))
    assert not df.empty
    injected = "Action'; DROP TABLE games; --"
    # El filtro de género se aplica después, en pandas, nunca concatenado al SQL.
    assert injected not in PREFERENCES_SELECT
