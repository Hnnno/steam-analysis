"""Consultas SQL parametrizadas usadas por el dashboard."""

from __future__ import annotations

GAMES_SELECT = """
    SELECT appid, name, developer, genres, release_year,
           ROUND(price, 2) AS price,
           average_playtime,
           ROUND(review_score, 1) AS review_score,
           total_ratings,
           ROUND(horas_por_dolar, 1) AS horas_por_dolar,
           ROUND(valor_score, 1) AS valor_score,
           categoria_precio
    FROM games
    WHERE release_year BETWEEN ? AND ?
      AND price BETWEEN ? AND ?
      AND (review_score >= ? OR review_score IS NULL)
      AND total_ratings >= ?
      AND (? = 0 OR price > 0)
    ORDER BY valor_score DESC
"""

PREFERENCES_SELECT = """
    SELECT appid, name, genres, ROUND(price, 2) AS price,
           ROUND(review_score, 1) AS review_score,
           average_playtime,
           ROUND(horas_por_dolar, 1) AS horas_por_dolar,
           ROUND(valor_score, 1) AS valor_score
    FROM games
    WHERE price <= ?
      AND average_playtime >= ?
      AND review_score IS NOT NULL
      AND valor_score IS NOT NULL
    ORDER BY valor_score DESC
"""


def games_query_params(
    year_min: int,
    year_max: int,
    price_min: float,
    price_max: float,
    score_min: float,
    min_ratings: int,
    paid_only: bool,
) -> tuple:
    return (
        year_min,
        year_max,
        price_min,
        price_max,
        score_min,
        min_ratings,
        1 if paid_only else 0,
    )


def preferences_query_params(max_price: float, min_playtime: float) -> tuple:
    return (max_price, min_playtime)
