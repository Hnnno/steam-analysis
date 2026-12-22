from steam_analysis.queries import PREFERENCES_SELECT, games_query_params, preferences_query_params
from steam_analysis.recommender import (
    build_feature_matrix,
    filter_by_preferences,
    recommend_similar,
)


def test_recommender_uses_appid_and_single_vector(clean_games):
    catalog, features = build_feature_matrix(clean_games)
    assert features.shape[0] == len(catalog)
    recs = recommend_similar(catalog, features, appid=10, n=2)
    assert not recs.empty
    assert 10 not in set(recs["appid"])
    assert recs["appid"].is_unique


def test_duplicate_names_are_distinguished_by_appid(clean_games):
    catalog, features = build_feature_matrix(clean_games)
    same_name = catalog[catalog["name"] == "Alpha Quest"]
    assert set(same_name["appid"]) == {10, 20}
    recs_10 = recommend_similar(catalog, features, appid=10, n=3)
    recs_20 = recommend_similar(catalog, features, appid=20, n=3)
    assert 10 not in set(recs_10["appid"])
    assert 20 not in set(recs_20["appid"])


def test_preferences_on_empty_catalog_return_empty(clean_games):
    result = filter_by_preferences(
        clean_games.iloc[0:0],
        genre="Action",
        max_price=50,
        min_playtime_hours=0,
        limit=15,
    )
    assert result.empty


def test_preferences_filter_by_individual_genre(clean_games):
    result = filter_by_preferences(
        clean_games,
        genre="RPG",
        max_price=50,
        min_playtime_hours=0,
        limit=15,
    )
    assert set(result["appid"]) == {20}


def test_sql_helpers_are_parameterized():
    params = games_query_params(2000, 2019, 0, 30, 60, 50, True)
    assert params == (2000, 2019, 0, 30, 60, 50, 1)
    assert "?" in PREFERENCES_SELECT
    assert "%s" not in PREFERENCES_SELECT
    assert "{" not in PREFERENCES_SELECT
    assert preferences_query_params(20, 5) == (20, 5)
