"""Filtros del dashboard sobre el catálogo de juegos."""

from __future__ import annotations

import pandas as pd

from steam_analysis.multivalue import contains_any_token


def filter_games(
    df: pd.DataFrame,
    genres_sel: list[str] | tuple[str, ...] | None,
    year_min: int,
    year_max: int,
    price_min: float,
    price_max: float,
    score_min: float,
    min_ratings: int,
    paid_only: bool,
) -> pd.DataFrame:
    work = df.copy()
    years = pd.to_numeric(work["release_year"], errors="coerce")
    mask = years.between(year_min, year_max)
    mask &= pd.to_numeric(work["price"], errors="coerce").between(price_min, price_max)
    scores = pd.to_numeric(work["review_score"], errors="coerce")
    mask &= scores.ge(score_min) | scores.isna()
    mask &= pd.to_numeric(work["total_ratings"], errors="coerce").fillna(0) >= min_ratings
    if paid_only:
        mask &= pd.to_numeric(work["price"], errors="coerce") > 0
    if genres_sel:
        mask &= contains_any_token(work["genres"], list(genres_sel))
    filtered = work.loc[mask].copy()
    if "valor_score" in filtered.columns:
        filtered = filtered.sort_values("valor_score", ascending=False, na_position="last")
    return filtered.reset_index(drop=True)


def sample_scatter(df: pd.DataFrame, n: int = 500, random_state: int = 42) -> pd.DataFrame:
    work = df[df["horas_por_dolar"].notna()]
    if len(work) <= n:
        return work
    return work.sample(n=n, random_state=random_state)
