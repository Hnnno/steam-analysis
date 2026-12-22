import pandas as pd
import pytest

from steam_analysis.cleaning import clean_steam_dataframe


@pytest.fixture
def raw_games() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "appid": 10,
                "name": "Alpha Quest",
                "developer": "Studio A;Studio B",
                "publisher": "Pub A",
                "genres": "Action;Indie",
                "release_date": "2015-03-01",
                "price": 10.0,
                "positive_ratings": 80,
                "negative_ratings": 20,
                "average_playtime": 600,
                "median_playtime": 300,
                "owners": "100000-200000",
            },
            {
                "appid": 20,
                "name": "Alpha Quest",
                "developer": "Studio B",
                "publisher": "Pub B",
                "genres": "Indie;RPG",
                "release_date": "2018-07-12",
                "price": 20.0,
                "positive_ratings": 40,
                "negative_ratings": 10,
                "average_playtime": 120,
                "median_playtime": 60,
                "owners": "20000-50000",
            },
            {
                "appid": 30,
                "name": "Free Arena",
                "developer": "Studio C",
                "publisher": "Pub C",
                "genres": "Action",
                "release_date": "2019-01-01",
                "price": 0.0,
                "positive_ratings": 200,
                "negative_ratings": 50,
                "average_playtime": 180,
                "median_playtime": 90,
                "owners": "500000-1000000",
            },
            {
                "appid": 40,
                "name": None,
                "developer": "Studio D",
                "publisher": "Pub D",
                "genres": "Casual",
                "release_date": "2016-05-05",
                "price": 5.0,
                "positive_ratings": 10,
                "negative_ratings": 0,
                "average_playtime": 30,
                "median_playtime": 10,
                "owners": "0-20000",
            },
            {
                "appid": 50,
                "name": "Tiny Ratings",
                "developer": "Studio A",
                "publisher": "Pub A",
                "genres": "Strategy;Indie",
                "release_date": "2012-11-11",
                "price": 15.0,
                "positive_ratings": 3,
                "negative_ratings": 1,
                "average_playtime": 90,
                "median_playtime": 40,
                "owners": "0-20000",
            },
            {
                "appid": 60,
                "name": "Old Classic",
                "developer": "Studio A",
                "publisher": "Pub A",
                "genres": "Action;Adventure",
                "release_date": "1998-06-01",
                "price": 8.0,
                "positive_ratings": 90,
                "negative_ratings": 10,
                "average_playtime": 240,
                "median_playtime": 120,
                "owners": "20000-50000",
            },
        ]
    )


@pytest.fixture
def clean_games(raw_games) -> pd.DataFrame:
    return clean_steam_dataframe(raw_games)
