"""Métricas derivadas, normalización y agregaciones del catálogo."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

from steam_analysis.multivalue import explode_column

MIN_REVIEWS_FOR_SCORE = 10
MINUTES_PER_HOUR = 60.0
# Equivale al clip original de 500 minutos por dólar, ahora en horas.
HORAS_POR_DOLAR_CLIP = 500.0 / MINUTES_PER_HOUR
TOTAL_RATINGS_CLIP = 50_000
RADAR_COLUMNS = ["review_score", "horas_por_dolar", "valor_score", "total_ratings"]


def minutes_to_hours(series: pd.Series) -> pd.Series:
    """SteamSpy reporta playtime en minutos; el análisis usa horas."""
    return pd.to_numeric(series, errors="coerce") / MINUTES_PER_HOUR


def compute_review_score(
    positive: pd.Series,
    negative: pd.Series,
    min_reviews: int = MIN_REVIEWS_FOR_SCORE,
) -> pd.Series:
    total = positive.fillna(0) + negative.fillna(0)
    score = np.where(total >= min_reviews, (positive / total * 100).round(1), np.nan)
    return pd.Series(score, index=positive.index, dtype="float64")


def compute_horas_por_dolar(playtime_hours: pd.Series, price: pd.Series) -> pd.Series:
    hours = pd.to_numeric(playtime_hours, errors="coerce")
    prices = pd.to_numeric(price, errors="coerce")
    values = np.where(prices > 0, (hours / prices).round(1), np.nan)
    return pd.Series(values, index=playtime_hours.index, dtype="float64")


def assign_price_category(price: pd.Series) -> pd.Series:
    return pd.cut(
        price,
        bins=[-0.1, 0, 5, 15, 30, 60, float("inf")],
        labels=["gratuito", "menos de $5", "$5–$15", "$15–$30", "$30–$60", "más de $60"],
    )


def compute_valor_score(df: pd.DataFrame) -> pd.Series:
    """Score 0–100: review 50% + horas/$ 35% + popularidad 15%."""
    total_ratings = df["total_ratings"]
    mask = (df["price"] > 0) & df["review_score"].notna() & (total_ratings >= MIN_REVIEWS_FOR_SCORE)
    result = pd.Series(np.nan, index=df.index, dtype="float64")
    if not mask.any():
        return result

    df_val = df.loc[mask, ["review_score", "horas_por_dolar", "total_ratings"]].copy()
    df_val["horas_por_dolar"] = df_val["horas_por_dolar"].clip(0, HORAS_POR_DOLAR_CLIP)
    df_val["total_ratings"] = df_val["total_ratings"].clip(0, TOTAL_RATINGS_CLIP)
    df_val = df_val.fillna(0)

    scaler = MinMaxScaler()
    scaled = scaler.fit_transform(df_val)
    weights = np.array([0.50, 0.35, 0.15])
    result.loc[mask] = (scaled @ weights * 100).round(1)
    return result


def add_derived_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Agrega review_score, total_ratings, horas_por_dolar, categoría y valor_score."""
    out = df.copy()
    positive = out["positive_ratings"] if "positive_ratings" in out.columns else 0
    negative = out["negative_ratings"] if "negative_ratings" in out.columns else 0
    out["total_ratings"] = pd.to_numeric(positive, errors="coerce").fillna(0) + pd.to_numeric(
        negative, errors="coerce"
    ).fillna(0)
    out["review_score"] = compute_review_score(
        pd.to_numeric(out.get("positive_ratings", 0), errors="coerce").fillna(0),
        pd.to_numeric(out.get("negative_ratings", 0), errors="coerce").fillna(0),
    )
    out["horas_por_dolar"] = compute_horas_por_dolar(out["average_playtime"], out["price"])
    out["categoria_precio"] = assign_price_category(out["price"])
    out["valor_score"] = compute_valor_score(out)
    return out


def min_max_scale(series: pd.Series, scale: float = 100.0) -> pd.Series:
    """Normaliza a [0, scale]. Si no hay variación o todo es NaN, evita dividir por cero."""
    values = pd.to_numeric(series, errors="coerce")
    if values.notna().sum() == 0:
        return pd.Series(0.0, index=series.index, dtype="float64")

    minimum = values.min()
    maximum = values.max()
    if pd.isna(minimum) or pd.isna(maximum) or maximum == minimum:
        filled = pd.Series(np.where(values.notna(), scale / 2.0, np.nan), index=series.index)
        return filled.astype("float64")

    scaled = (values - minimum) / (maximum - minimum) * scale
    return scaled.astype("float64")


def normalize_radar_frame(df: pd.DataFrame, columns: list[str] | None = None) -> pd.DataFrame:
    cols = columns or RADAR_COLUMNS
    normalized = pd.DataFrame(index=df.index)
    for column in cols:
        if column not in df.columns:
            normalized[column] = 0.0
        else:
            normalized[column] = min_max_scale(df[column]).fillna(0.0)
    return normalized


def yearly_launch_stats(df: pd.DataFrame, min_ratings: int = 50) -> pd.DataFrame:
    """Cuenta todos los lanzamientos y calcula promedios de calidad por separado."""
    work = df.copy()
    work["release_year"] = pd.to_numeric(work["release_year"], errors="coerce")
    work = work[work["release_year"].notna()]
    if work.empty:
        return pd.DataFrame(
            columns=[
                "release_year",
                "lanzamientos",
                "review_promedio",
                "precio_promedio",
                "playtime_promedio",
                "ratings_totales",
            ]
        )

    launches = (
        work.groupby("release_year", as_index=False)
        .size()
        .rename(columns={"size": "lanzamientos"})
    )

    quality_mask = work["review_score"].notna() & (work["total_ratings"] >= min_ratings)
    quality = work.loc[quality_mask]
    if quality.empty:
        stats = launches.copy()
        stats["review_promedio"] = np.nan
        stats["precio_promedio"] = np.nan
        stats["playtime_promedio"] = np.nan
        stats["ratings_totales"] = 0
        stats["release_year"] = stats["release_year"].astype(int)
        return stats.sort_values("release_year").reset_index(drop=True)

    grouped = quality.groupby("release_year").agg(
        review_promedio=("review_score", "mean"),
        precio_promedio=("price", lambda s: s[s > 0].mean() if (s > 0).any() else np.nan),
        playtime_promedio=("average_playtime", "mean"),
        ratings_totales=("total_ratings", "sum"),
    )
    stats = launches.merge(grouped, on="release_year", how="left")
    stats["review_promedio"] = stats["review_promedio"].round(1)
    stats["precio_promedio"] = stats["precio_promedio"].round(2)
    stats["playtime_promedio"] = stats["playtime_promedio"].round(1)
    stats["ratings_totales"] = stats["ratings_totales"].fillna(0).astype(int)
    stats["release_year"] = stats["release_year"].astype(int)
    return stats.sort_values("release_year").reset_index(drop=True)


def genre_overview(
    df: pd.DataFrame,
    min_ratings: int = 100,
    min_games: int = 40,
    limit: int | None = 12,
) -> pd.DataFrame:
    """Promedios por género individual, incluyendo juegos multigénero."""
    work = df[df["review_score"].notna() & (df["total_ratings"] >= min_ratings)].copy()
    exploded = explode_column(work, "genres")
    if exploded.empty:
        return pd.DataFrame(
            columns=[
                "genres",
                "total_juegos",
                "review_promedio",
                "precio_promedio",
                "playtime_promedio",
                "horas_dolar_promedio",
                "valor_promedio",
            ]
        )

    grouped = exploded.groupby("genres").agg(
        total_juegos=("genres", "size"),
        review_promedio=("review_score", "mean"),
        precio_promedio=("price", lambda s: s[s > 0].mean() if (s > 0).any() else np.nan),
        playtime_promedio=("average_playtime", "mean"),
        horas_dolar_promedio=("horas_por_dolar", "mean"),
        valor_promedio=("valor_score", "mean"),
    )
    grouped = grouped[grouped["total_juegos"] >= min_games]
    grouped = grouped.sort_values("review_promedio", ascending=False)
    if limit is not None:
        grouped = grouped.head(limit)
    grouped = grouped.reset_index()
    grouped["review_promedio"] = grouped["review_promedio"].round(1)
    grouped["precio_promedio"] = grouped["precio_promedio"].round(2)
    grouped["playtime_promedio"] = grouped["playtime_promedio"].round(1)
    grouped["horas_dolar_promedio"] = grouped["horas_dolar_promedio"].round(1)
    grouped["valor_promedio"] = grouped["valor_promedio"].round(1)
    return grouped


def developer_ranking(
    df: pd.DataFrame,
    min_ratings: int = 50,
    min_games: int = 5,
    limit: int | None = 20,
) -> pd.DataFrame:
    """Ranking por desarrolladora individual, explotando nombres múltiples."""
    work = df[
        df["review_score"].notna()
        & (df["total_ratings"] >= min_ratings)
        & df["developer"].notna()
        & (df["developer"].astype(str).str.strip() != "")
    ].copy()
    exploded = explode_column(work, "developer")
    if exploded.empty:
        return pd.DataFrame(
            columns=[
                "developer",
                "juegos_publicados",
                "review_promedio",
                "ratings_totales",
                "precio_promedio",
                "horas_dolar_promedio",
            ]
        )

    grouped = exploded.groupby("developer").agg(
        juegos_publicados=("developer", "size"),
        review_promedio=("review_score", "mean"),
        ratings_totales=("total_ratings", "sum"),
        precio_promedio=("price", lambda s: s[s > 0].mean() if (s > 0).any() else np.nan),
        horas_dolar_promedio=("horas_por_dolar", "mean"),
    )
    grouped = grouped[grouped["juegos_publicados"] >= min_games]
    grouped = grouped.sort_values("review_promedio", ascending=False)
    if limit is not None:
        grouped = grouped.head(limit)
    grouped = grouped.reset_index()
    grouped["review_promedio"] = grouped["review_promedio"].round(1)
    grouped["precio_promedio"] = grouped["precio_promedio"].round(2)
    grouped["horas_dolar_promedio"] = grouped["horas_dolar_promedio"].round(1)
    grouped["ratings_totales"] = grouped["ratings_totales"].astype(int)
    return grouped


def genre_value_overview(
    df: pd.DataFrame,
    min_games: int = 20,
    limit: int | None = 12,
) -> pd.DataFrame:
    work = df[df["valor_score"].notna()].copy()
    exploded = explode_column(work, "genres")
    if exploded.empty:
        return pd.DataFrame(columns=["genres", "juegos", "valor_promedio"])
    grouped = exploded.groupby("genres").agg(
        juegos=("genres", "size"),
        valor_promedio=("valor_score", "mean"),
    )
    grouped = grouped[grouped["juegos"] >= min_games]
    grouped = grouped.sort_values("valor_promedio", ascending=False)
    if limit is not None:
        grouped = grouped.head(limit)
    grouped = grouped.reset_index()
    grouped["valor_promedio"] = grouped["valor_promedio"].round(1)
    return grouped
