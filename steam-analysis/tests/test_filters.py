import numpy as np
import pandas as pd
import pytest

from steam_analysis.filters import filter_games, sample_scatter


def _catalog() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "appid": [1, 2, 3, 4, 5],
            "release_year": [2010, 2015, 2015, 2020, 2015],
            "price": [0.0, 10.0, 10.0, 20.0, 10.0],
            "review_score": [80.0, np.nan, 50.0, 90.0, 70.0],
            "total_ratings": [100, np.nan, 5, 200, 80],
            "genres": ["Action", "Indie", "RPG", "Action;Indie", "Casual"],
            "valor_score": [10.0, np.nan, 50.0, 80.0, 20.0],
        }
    )


def _filter(df: pd.DataFrame | None = None, **overrides) -> pd.DataFrame:
    params = {
        "genres_sel": None,
        "year_min": 2010,
        "year_max": 2020,
        "price_min": 0,
        "price_max": 20,
        "score_min": 0,
        "min_ratings": 0,
        "paid_only": False,
    }
    params.update(overrides)
    return filter_games(_catalog() if df is None else df, **params)


def test_filter_games_year_and_price_ranges_are_inclusive():
    by_year = _filter(year_min=2015, year_max=2015)
    assert set(by_year["appid"]) == {2, 3, 5}

    by_price = _filter(price_min=10, price_max=10)
    assert set(by_price["appid"]) == {2, 3, 5}

    edges = _filter(year_min=2010, year_max=2020, price_min=0, price_max=20)
    assert set(edges["appid"]) == {1, 2, 3, 4, 5}


def test_filter_games_keeps_nan_review_score_when_score_min_applies():
    filtered = _filter(score_min=60)
    assert set(filtered["appid"]) == {1, 2, 4, 5}
    nan_row = filtered.loc[filtered["appid"] == 2].iloc[0]
    assert pd.isna(nan_row["review_score"])
    assert 3 not in set(filtered["appid"])


def test_filter_games_treats_nan_total_ratings_as_zero():
    filtered = _filter(min_ratings=50)
    assert set(filtered["appid"]) == {1, 4, 5}
    assert 2 not in set(filtered["appid"])


def test_filter_games_paid_only_excludes_zero_price():
    filtered = _filter(paid_only=True)
    assert 1 not in set(filtered["appid"])
    assert set(filtered["appid"]) == {2, 3, 4, 5}
    assert (filtered["price"] > 0).all()


def test_filter_games_empty_or_none_genres_do_not_filter():
    all_ids = {1, 2, 3, 4, 5}
    assert set(_filter(genres_sel=None)["appid"]) == all_ids
    assert set(_filter(genres_sel=[])["appid"]) == all_ids
    assert set(_filter(genres_sel=())["appid"]) == all_ids


def test_filter_games_genre_selection_matches_any_token():
    filtered = _filter(genres_sel=["Action"])
    assert set(filtered["appid"]) == {1, 4}


def test_filter_games_sorts_valor_score_descending_with_nan_last():
    filtered = _filter()
    assert list(filtered["appid"]) == [4, 3, 5, 1, 2]
    assert pd.isna(filtered.iloc[-1]["valor_score"])


def test_filter_games_resets_index_and_does_not_mutate_input():
    source = _catalog()
    source.index = [10, 20, 30, 40, 50]
    original = source.copy()

    filtered = _filter(source, year_min=2015, year_max=2015)

    assert list(filtered.index) == list(range(len(filtered)))
    pd.testing.assert_frame_equal(source, original)


def test_sample_scatter_drops_nan_horas_por_dolar():
    df = pd.DataFrame(
        {
            "appid": [1, 2, 3, 4],
            "horas_por_dolar": [1.0, np.nan, 2.5, np.nan],
        }
    )
    sampled = sample_scatter(df, n=10)
    assert list(sampled["appid"]) == [1, 3]
    assert sampled["horas_por_dolar"].notna().all()


def test_sample_scatter_returns_all_rows_when_at_most_n(clean_games):
    paid = clean_games[clean_games["horas_por_dolar"].notna()]
    sampled = sample_scatter(clean_games, n=len(paid))
    assert len(sampled) == len(paid)
    assert set(sampled["appid"]) == set(paid["appid"])

    sampled_more = sample_scatter(clean_games, n=len(paid) + 50)
    assert set(sampled_more["appid"]) == set(paid["appid"])


def test_sample_scatter_is_deterministic_with_random_state():
    df = pd.DataFrame(
        {
            "appid": list(range(20)),
            "horas_por_dolar": [float(i) for i in range(20)],
        }
    )
    sample_a = sample_scatter(df, n=5, random_state=42)
    sample_b = sample_scatter(df, n=5, random_state=42)
    sample_other = sample_scatter(df, n=5, random_state=7)
    assert list(sample_a["appid"]) == list(sample_b["appid"])
    assert list(sample_a["appid"]) != list(sample_other["appid"])
    assert len(sample_a) == 5


def test_sample_scatter_requires_horas_por_dolar_column():
    with pytest.raises(KeyError, match="horas_por_dolar"):
        sample_scatter(pd.DataFrame({"appid": [1]}))
