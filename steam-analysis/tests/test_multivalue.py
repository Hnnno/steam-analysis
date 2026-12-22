import pandas as pd

from steam_analysis.filters import filter_games
from steam_analysis.metrics import developer_ranking, genre_overview
from steam_analysis.multivalue import (
    contains_any_token,
    contains_token,
    explode_column,
    split_multi_value,
    unique_tokens,
)


def test_split_multi_value_uses_semicolon():
    assert split_multi_value("Action;Indie;RPG") == ["Action", "Indie", "RPG"]
    assert split_multi_value("Action,Indie") == ["Action,Indie"]
    assert split_multi_value(None) == []
    assert split_multi_value("  ") == []


def test_unique_tokens_lists_individual_genres():
    series = pd.Series(["Action;Indie", "Indie;RPG", "Action"])
    assert unique_tokens(series) == ["Action", "Indie", "RPG"]


def test_explode_column_creates_one_row_per_token():
    df = pd.DataFrame({"name": ["A", "B"], "genres": ["Action;Indie", "RPG"]})
    exploded = explode_column(df, "genres")
    assert list(exploded["genres"]) == ["Action", "Indie", "RPG"]


def test_empty_genre_masks_are_boolean():
    empty = pd.Series([], dtype=object, name="genres")
    any_mask = contains_any_token(empty, ["Action"])
    one_mask = contains_token(empty, "Action")
    assert any_mask.dtype == bool
    assert one_mask.dtype == bool
    assert any_mask.empty
    assert one_mask.empty


def test_filter_games_with_genre_on_empty_catalog_returns_empty(clean_games):
    empty = clean_games.iloc[0:0]
    filtered = filter_games(
        empty,
        genres_sel=["Action"],
        year_min=1990,
        year_max=2020,
        price_min=0,
        price_max=100,
        score_min=0,
        min_ratings=0,
        paid_only=False,
    )
    assert filtered.empty


def test_genre_filter_includes_multigenre_games(clean_games):
    mask = contains_any_token(clean_games["genres"], ["Action"])
    names = set(clean_games.loc[mask, "name"])
    assert "Alpha Quest" in names
    assert "Free Arena" in names
    assert "Old Classic" in names


def test_filter_games_matches_individual_genre(clean_games):
    filtered = filter_games(
        clean_games,
        genres_sel=["RPG"],
        year_min=1990,
        year_max=2020,
        price_min=0,
        price_max=100,
        score_min=0,
        min_ratings=0,
        paid_only=False,
    )
    assert set(filtered["appid"]) == {20}


def test_genre_overview_counts_multigenre_titles(clean_games):
    overview = genre_overview(clean_games, min_ratings=10, min_games=1, limit=None)
    counts = dict(zip(overview["genres"], overview["total_juegos"]))
    assert counts["Action"] >= 2
    assert counts["Indie"] >= 2
    assert "Action;Indie" not in counts


def test_developer_ranking_splits_shared_studios(clean_games):
    ranking = developer_ranking(clean_games, min_ratings=10, min_games=1, limit=None)
    counts = dict(zip(ranking["developer"], ranking["juegos_publicados"]))
    assert counts["Studio B"] == 2
    assert counts["Studio A"] >= 2
    assert "Studio A;Studio B" not in counts
