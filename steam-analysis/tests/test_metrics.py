import pandas as pd

from steam_analysis.db import playtime_bounds, price_bounds
from steam_analysis.filters import sample_scatter
from steam_analysis.metrics import (
    genre_overview,
    min_max_scale,
    normalize_radar_frame,
    yearly_launch_stats,
)


def test_min_max_scale_handles_constant_and_nan_columns():
    constant = pd.Series([5.0, 5.0, 5.0])
    scaled = min_max_scale(constant)
    assert list(scaled) == [50.0, 50.0, 50.0]

    missing = pd.Series([None, None, None], dtype="float64")
    assert list(min_max_scale(missing)) == [0.0, 0.0, 0.0]


def test_normalize_radar_frame_never_divides_by_zero():
    df = pd.DataFrame(
        {
            "review_score": [80.0, 80.0],
            "horas_por_dolar": [None, None],
            "valor_score": [10.0, 20.0],
            "total_ratings": [100, 100],
        }
    )
    normalized = normalize_radar_frame(df)
    assert normalized.isna().sum().sum() == 0
    assert normalized["review_score"].tolist() == [50.0, 50.0]
    assert normalized["horas_por_dolar"].tolist() == [0.0, 0.0]
    assert normalized["valor_score"].tolist() == [0.0, 100.0]


def test_yearly_launch_stats_counts_all_games_and_filters_reviews(clean_games):
    stats = yearly_launch_stats(clean_games, min_ratings=50)
    by_year = stats.set_index("release_year")
    assert by_year.loc[2015, "lanzamientos"] == 1
    assert by_year.loc[2012, "lanzamientos"] == 1
    assert pd.isna(by_year.loc[2012, "review_promedio"])
    assert by_year.loc[2015, "review_promedio"] == 80.0
    assert 1998 in by_year.index


def test_price_and_playtime_bounds_round_up_fractional_maxima():
    prices = pd.DataFrame({"price": [0.0, 19.99, 59.99]})
    assert price_bounds(prices) == (0, 60)
    playtime = pd.DataFrame({"average_playtime": [1.2, 10.1]})
    assert playtime_bounds(playtime) == (0, 11)


def test_top_playtime_genre_is_not_limited_to_top_review_genres():
    rows = []
    for idx in range(12):
        rows.append(
            {
                "genres": f"HighReview{idx}",
                "review_score": 90.0,
                "total_ratings": 120,
                "price": 10.0,
                "average_playtime": 2.0,
                "horas_por_dolar": 0.2,
                "valor_score": 50.0,
            }
        )
    rows.append(
        {
            "genres": "LongPlay",
            "review_score": 70.0,
            "total_ratings": 120,
            "price": 10.0,
            "average_playtime": 40.0,
            "horas_por_dolar": 4.0,
            "valor_score": 40.0,
        }
    )
    df = pd.DataFrame(rows)
    top_reviews = genre_overview(df, min_ratings=100, min_games=1, limit=12)
    all_genres = genre_overview(df, min_ratings=100, min_games=1, limit=None)
    assert "LongPlay" not in set(top_reviews["genres"])
    playtime_leader = all_genres.sort_values("playtime_promedio", ascending=False).iloc[0]
    assert playtime_leader["genres"] == "LongPlay"


def test_sample_scatter_is_reproducible_and_not_head_biased(clean_games):
    sample_a = sample_scatter(clean_games, n=2, random_state=42)
    sample_b = sample_scatter(clean_games, n=2, random_state=42)
    assert list(sample_a["appid"]) == list(sample_b["appid"])
    paid = clean_games[clean_games["horas_por_dolar"].notna()]
    assert set(sample_a["appid"]).issubset(set(paid["appid"]))
