"""Recomendador por similitud coseno contra un único juego."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import MinMaxScaler

FEATURE_COLUMNS = [
    "price",
    "average_playtime",
    "review_score",
    "horas_por_dolar",
    "valor_score",
    "total_ratings",
]


def eligible_for_recommender(df: pd.DataFrame) -> pd.DataFrame:
    work = df.copy()
    mask = (
        work["review_score"].notna()
        & (work["price"] > 0)
        & (work["average_playtime"] > 0)
        & (work["total_ratings"] >= 20)
    )
    return work.loc[mask].reset_index(drop=True)


def build_feature_matrix(df: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray]:
    """Devuelve el catálogo elegible y la matriz de features (sin matriz n×n)."""
    catalog = eligible_for_recommender(df)
    if catalog.empty:
        return catalog, np.zeros((0, 0))

    genre_dummies = catalog["genres"].fillna("").str.get_dummies(sep=";")
    scaler = MinMaxScaler()
    numeric = catalog[FEATURE_COLUMNS].apply(pd.to_numeric, errors="coerce").fillna(0)
    num_scaled = pd.DataFrame(
        scaler.fit_transform(numeric),
        columns=FEATURE_COLUMNS,
        index=catalog.index,
    )
    features = pd.concat([genre_dummies * 0.4, num_scaled * 0.6], axis=1)
    return catalog, features.to_numpy(dtype=float)


def recommend_similar(
    catalog: pd.DataFrame,
    features: np.ndarray,
    appid: int,
    n: int = 10,
) -> pd.DataFrame:
    """Similitud solo contra el vector del juego seleccionado: O(n)."""
    if catalog.empty or features.size == 0:
        return pd.DataFrame()

    matches = catalog.index[catalog["appid"] == appid]
    if len(matches) == 0:
        return pd.DataFrame()

    idx = int(matches[0])
    similarities = cosine_similarity(features[idx : idx + 1], features)[0]
    order = np.argsort(similarities)[::-1]
    order = [i for i in order if i != idx][:n]
    if not order:
        return pd.DataFrame()

    result = catalog.iloc[order].copy()
    result["similitud (%)"] = [round(float(similarities[i]) * 100, 1) for i in order]
    columns = [
        "appid",
        "name",
        "genres",
        "price",
        "review_score",
        "horas_por_dolar",
        "valor_score",
        "similitud (%)",
    ]
    present = [column for column in columns if column in result.columns]
    return result[present].reset_index(drop=True)


def filter_by_preferences(
    df: pd.DataFrame,
    genre: str | None,
    max_price: float,
    min_playtime_hours: float,
    limit: int = 15,
) -> pd.DataFrame:
    from steam_analysis.multivalue import contains_token

    required = {"price", "average_playtime", "review_score", "valor_score", "genres"}
    if df.empty or not required.issubset(df.columns):
        return pd.DataFrame()

    work = df[
        (df["price"] <= max_price)
        & (df["average_playtime"] >= min_playtime_hours)
        & df["review_score"].notna()
        & df["valor_score"].notna()
    ].copy()
    if genre and genre != "Cualquiera":
        work = work[contains_token(work["genres"], genre)]
    work = work.sort_values("valor_score", ascending=False).head(limit)
    columns = [
        "appid",
        "name",
        "genres",
        "price",
        "review_score",
        "average_playtime",
        "horas_por_dolar",
        "valor_score",
    ]
    present = [column for column in columns if column in work.columns]
    return work[present].reset_index(drop=True)
