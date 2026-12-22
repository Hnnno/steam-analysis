from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from steam_analysis.db import (
    database_has_games_table,
    load_games,
    playtime_bounds,
    price_bounds,
    query,
    year_bounds,
)
from steam_analysis.filters import filter_games, sample_scatter
from steam_analysis.metrics import (
    developer_ranking,
    genre_overview,
    normalize_radar_frame,
    yearly_launch_stats,
)
from steam_analysis.multivalue import unique_tokens
from steam_analysis.paths import DB_PATH, PROJECT_ROOT
from steam_analysis.queries import (
    GAMES_SELECT,
    PREFERENCES_SELECT,
    games_query_params,
    preferences_query_params,
)
from steam_analysis.recommender import (
    build_feature_matrix,
    filter_by_preferences,
    recommend_similar,
)
from steam_analysis.steam_api import SteamAPIError, fetch_steam_data

st.set_page_config(
    page_title="Steam Value Analyzer",
    page_icon="🎮",
    layout="wide",
)

ROOT = Path(__file__).resolve().parent
DB_FILE = ROOT / "data" / "clean" / "steam.db"


def _db_path() -> Path:
    return DB_FILE if DB_FILE.exists() else DB_PATH


def render_missing_database() -> None:
    st.error("No se encontró una base de datos lista para el dashboard.")
    st.markdown(
        f"""
        El archivo `{_db_path()}` no existe o no contiene la tabla `games`.

        **Cómo generar `steam.db`:**
        1. Descargá `steam.csv` desde
           [Kaggle — Steam Store Games](https://www.kaggle.com/datasets/nikdavis/steam-store-games).
        2. Colocá el CSV en `steam-analysis/data/raw/steam.csv`.
        3. Desde `steam-analysis/`, ejecutá `notebooks/01_cleaning.ipynb`
           (crea `data/raw/`, `data/clean/` e `img/` si faltan).
        4. Confirmá que exista `steam-analysis/data/clean/steam.db` con la tabla `games`.
        5. Volvé a lanzar el dashboard con `streamlit run steam-analysis/app.py`.

        El directorio del proyecto se resuelve desde `{PROJECT_ROOT}`.
        """
    )
    st.stop()


if not database_has_games_table(_db_path()):
    render_missing_database()


@st.cache_data
def load_catalog():
    return load_games(_db_path())


@st.cache_data
def get_filter_options():
    catalog = load_catalog()
    generos = unique_tokens(catalog["genres"])
    anios = year_bounds(catalog)
    precio_min, precio_max = price_bounds(catalog)
    play_min, play_max = playtime_bounds(catalog)
    return generos, anios, precio_min, precio_max, play_min, play_max


@st.cache_data
def load_main(
    generos_sel,
    anio_min,
    anio_max,
    precio_min,
    precio_max,
    score_min,
    min_ratings,
    solo_pago,
):
    params = games_query_params(
        anio_min, anio_max, precio_min, precio_max, score_min, min_ratings, solo_pago
    )
    df = query(GAMES_SELECT, params=params, db_path=_db_path())
    return filter_games(
        df,
        generos_sel,
        anio_min,
        anio_max,
        precio_min,
        precio_max,
        score_min,
        min_ratings,
        solo_pago,
    )


@st.cache_data
def load_all_for_recommender():
    catalog = load_catalog()
    from steam_analysis.recommender import eligible_for_recommender

    return eligible_for_recommender(catalog)


@st.cache_data
def load_evolucion():
    return yearly_launch_stats(load_catalog(), min_ratings=50)


@st.cache_data
def load_generos_overview():
    return genre_overview(load_catalog(), min_ratings=100, min_games=40, limit=12)


@st.cache_data
def load_desarrolladoras():
    return developer_ranking(load_catalog(), min_ratings=50, min_games=5, limit=20)


@st.cache_data(ttl=3600)
def cached_steam_data(appid):
    """Cachea solo respuestas válidas. Los errores se relanzan y no quedan cacheados."""
    return fetch_steam_data(int(appid))


@st.cache_data
def recommender_features():
    catalog = load_all_for_recommender()
    return build_feature_matrix(catalog)


def get_recommendations(appid, n=10):
    catalog, features = recommender_features()
    return recommend_similar(catalog, features, int(appid), n=n)


def game_label(appid, names_by_id):
    name = names_by_id.get(appid, "Juego")
    return f"{name} · {int(appid)}"


# ================================================================
# Sidebar
# ================================================================
st.sidebar.title("🎮 Filtros")

generos_opts, anios_opts, precio_lo, precio_hi, play_lo, play_hi = get_filter_options()

if not anios_opts:
    st.warning("La base no tiene años de lanzamiento válidos.")
    st.stop()

with st.sidebar.expander("Género", expanded=True):
    generos_sel = st.multiselect("Seleccionar géneros", generos_opts, placeholder="Todos")

with st.sidebar.expander("Año de lanzamiento", expanded=True):
    anio_min, anio_max = st.select_slider(
        "Rango de años",
        options=anios_opts,
        value=(anios_opts[0], anios_opts[-1]),
    )

with st.sidebar.expander("Precio", expanded=True):
    precio_min, precio_max = st.slider(
        "Rango de precio (USD)",
        min_value=float(precio_lo),
        max_value=float(precio_hi),
        value=(float(precio_lo), float(precio_hi)),
        step=1.0,
    )

with st.sidebar.expander("Calidad", expanded=False):
    score_min = st.slider("Review score mínimo (%)", 0, 100, 60, step=5)
    min_ratings = st.slider("Mínimo de reviews", 10, 500, 50, step=10)
    solo_pago = st.checkbox("Solo juegos de pago", value=True)

df = load_main(
    tuple(generos_sel),
    anio_min,
    anio_max,
    precio_min,
    precio_max,
    score_min,
    min_ratings,
    solo_pago,
)

# ================================================================
# Header y tabs
# ================================================================
st.title("Steam Value Analyzer")
st.caption("¿Qué juegos realmente valen su precio? · fuente: Kaggle + Steam API")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Exploración",
    "Detalle de juego",
    "Recomendador",
    "Evolución histórica",
    "Géneros",
    "Desarrolladoras",
])

# ================================================================
# TAB 1 — Exploración
# ================================================================
with tab1:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Juegos encontrados", f"{len(df):,}")
    c2.metric("Precio promedio", f"${df['price'].mean():.2f}" if len(df) else "—")
    c3.metric("Review score promedio", f"{df['review_score'].mean():.1f}%" if len(df) else "—")
    c4.metric(
        "Valor score promedio",
        f"{df['valor_score'].mean():.1f}" if df["valor_score"].notna().any() else "—",
    )

    st.divider()
    col_a, col_b = st.columns([3, 2])

    with col_a:
        st.subheader("Precio vs tiempo de juego")
        df_sc = sample_scatter(df, n=500, random_state=42)
        fig = px.scatter(
            df_sc,
            x="price",
            y="average_playtime",
            size="horas_por_dolar",
            color="review_score",
            hover_name="name",
            hover_data={
                "price": True,
                "review_score": True,
                "horas_por_dolar": True,
                "genres": True,
            },
            color_continuous_scale="Viridis",
            labels={
                "price": "Precio (USD)",
                "average_playtime": "Horas promedio",
                "review_score": "Review (%)",
            },
            size_max=25,
            opacity=0.75,
        )
        fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=380)
        st.plotly_chart(fig, use_container_width=True)

    with col_b:
        st.subheader("Top 20 — valor score")
        top20 = df[df["valor_score"].notna()].head(20)
        fig2 = px.bar(
            top20.sort_values("valor_score"),
            x="valor_score",
            y="name",
            orientation="h",
            color="valor_score",
            color_continuous_scale="Oranges",
            labels={"valor_score": "Valor", "name": ""},
            hover_data={"price": True, "review_score": True, "horas_por_dolar": True},
        )
        fig2.update_layout(
            margin=dict(l=0, r=0, t=0, b=0),
            height=380,
            coloraxis_showscale=False,
        )
        st.plotly_chart(fig2, use_container_width=True)

    st.subheader("Tabla completa")
    st.dataframe(
        df[
            [
                "appid",
                "name",
                "genres",
                "price",
                "review_score",
                "average_playtime",
                "horas_por_dolar",
                "valor_score",
                "total_ratings",
                "developer",
                "release_year",
            ]
        ].reset_index(drop=True),
        use_container_width=True,
        height=320,
    )

# ================================================================
# TAB 2 — Detalle de juego + Steam API + comparativa de precio
# ================================================================
with tab2:
    st.subheader("Vista de detalle por juego")

    if len(df) == 0:
        st.warning("No hay juegos con los filtros actuales.")
    else:
        names_by_id = dict(zip(df["appid"].astype(int), df["name"]))
        juego_appid = st.selectbox(
            "Seleccioná un juego",
            df["appid"].astype(int).tolist(),
            format_func=lambda appid: game_label(appid, names_by_id),
            index=0,
        )
        row = df[df["appid"].astype(int) == int(juego_appid)].iloc[0]
        juego_sel = row["name"]

        col1, col2, col3 = st.columns(3)
        col1.metric("Precio (dataset)", f"${row['price']:.2f}")
        col2.metric(
            "Review score",
            f"{row['review_score']:.1f}%" if pd.notna(row["review_score"]) else "—",
        )
        col3.metric(
            "Valor score",
            f"{row['valor_score']:.1f}" if pd.notna(row["valor_score"]) else "—",
        )

        col4, col5, col6 = st.columns(3)
        col4.metric(
            "Playtime promedio",
            f"{row['average_playtime']:.1f} h" if pd.notna(row["average_playtime"]) else "—",
        )
        col5.metric(
            "Horas por dólar",
            f"{row['horas_por_dolar']}" if pd.notna(row["horas_por_dolar"]) else "—",
        )
        col6.metric(
            "Total reviews",
            f"{int(row['total_ratings']):,}" if pd.notna(row["total_ratings"]) else "—",
        )

        st.divider()

        col_info, col_api = st.columns([1, 1])

        with col_info:
            st.markdown(
                f"""
            | Campo | Valor |
            |---|---|
            | Desarrolladora | {row['developer']} |
            | Género | {row['genres']} |
            | Año de lanzamiento | {
                int(row['release_year']) if pd.notna(row['release_year']) else '—'
            } |
            | Categoría de precio | {row['categoria_precio']} |
            | AppID | {int(row['appid']) if pd.notna(row['appid']) else '—'} |
            """
            )

        with col_api:
            st.subheader("Datos en tiempo real (Steam API)")
            appid = row.get("appid")

            if appid and not pd.isna(appid):
                steam = None
                try:
                    with st.spinner("Consultando Steam API..."):
                        steam = cached_steam_data(int(appid))
                except SteamAPIError as exc:
                    st.error(f"No se pudieron obtener datos de Steam: {exc}")

                if steam and steam.get("available"):
                    if steam["header_image"]:
                        st.image(steam["header_image"], use_container_width=True)

                    st.markdown(f"**{steam['name']}**")
                    if steam["description"]:
                        st.caption(steam["description"][:300] + "...")

                    m1, m2 = st.columns(2)
                    m1.metric("Precio actual (Steam)", steam["price_fmt"])
                    if steam["metacritic"]:
                        m2.metric("Metacritic", f"{steam['metacritic']}/100")

                    precio_dataset = row["price"]
                    precio_base = steam.get("price_initial")
                    precio_final = steam.get("price_final")

                    if (
                        precio_dataset > 0
                        and steam.get("price_status") == "paid"
                        and precio_base is not None
                        and precio_base > 0
                    ):
                        diff = precio_base - precio_dataset
                        diff_pct = (diff / precio_dataset) * 100
                        st.divider()
                        st.subheader("Comparativa de precio")
                        fig_precio = go.Figure(
                            go.Bar(
                                x=[
                                    "Precio en dataset\n(Kaggle ~2019)",
                                    "Precio base actual\n(Steam, sin descuento)",
                                ],
                                y=[precio_dataset, precio_base],
                                marker_color=["#5b8db8", "#e07b39"],
                                text=[f"${precio_dataset:.2f}", f"${precio_base:.2f}"],
                                textposition="outside",
                            )
                        )
                        fig_precio.update_layout(
                            height=300,
                            margin=dict(l=0, r=0, t=10, b=0),
                            yaxis_title="Precio (USD)",
                            showlegend=False,
                        )
                        st.plotly_chart(fig_precio, use_container_width=True)
                        delta_str = (
                            f"+${diff:.2f} (+{diff_pct:.1f}%)"
                            if diff >= 0
                            else f"-${abs(diff):.2f} ({diff_pct:.1f}%)"
                        )
                        st.caption(f"Variación del precio base: {delta_str} desde el dataset")
                        if steam.get("on_sale") and precio_final is not None:
                            st.info(
                                f"Hoy está en descuento ({steam.get('discount_percent', 0)}%): "
                                f"precio final ${precio_final:.2f}."
                            )
                    elif steam.get("price_status") == "unavailable":
                        st.info("Sin precio disponible en Steam para este juego.")
                    elif steam.get("is_free"):
                        st.info("Este juego es gratuito en Steam.")

                    st.link_button("Ver en Steam →", steam["steam_url"])
                elif steam and not steam.get("available"):
                    st.info("Steam no devolvió ficha para este AppID.")
            else:
                st.info("Este juego no tiene AppID disponible.")

        st.divider()

        st.subheader("¿Cómo se compara con el resto?")
        df_norm = normalize_radar_frame(
            df, ["review_score", "horas_por_dolar", "valor_score", "total_ratings"]
        )

        vals_juego = df_norm.loc[row.name]
        vals_prom = df_norm.mean()
        categorias = ["Review score", "Horas/$", "Valor score", "Popularidad"]

        fig_radar = go.Figure()
        fig_radar.add_trace(
            go.Scatterpolar(
                r=[
                    vals_juego["review_score"],
                    vals_juego["horas_por_dolar"],
                    vals_juego["valor_score"],
                    vals_juego["total_ratings"],
                ],
                theta=categorias,
                fill="toself",
                name=str(juego_sel)[:30],
                line_color="#e07b39",
            )
        )
        fig_radar.add_trace(
            go.Scatterpolar(
                r=[
                    vals_prom["review_score"],
                    vals_prom["horas_por_dolar"],
                    vals_prom["valor_score"],
                    vals_prom["total_ratings"],
                ],
                theta=categorias,
                fill="toself",
                opacity=0.4,
                name="Promedio del catálogo",
                line_color="#5b8db8",
            )
        )
        fig_radar.update_layout(
            polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
            height=400,
            margin=dict(l=40, r=40, t=40, b=40),
        )
        st.plotly_chart(fig_radar, use_container_width=True)

# ================================================================
# TAB 3 — Recomendador
# ================================================================
with tab3:
    st.subheader("Recomendador de juegos")
    st.caption("Basado en similitud de género, precio, playtime y review score (cosine similarity)")

    df_all = load_all_for_recommender()

    if df_all.empty:
        st.warning("No hay suficientes juegos para recomendar.")
    else:
        rec_names = dict(zip(df_all["appid"].astype(int), df_all["name"]))
        juego_base_id = st.selectbox(
            "Seleccioná un juego como base",
            sorted(
                df_all["appid"].astype(int).tolist(),
                key=lambda appid: rec_names.get(appid, ""),
            ),
            format_func=lambda appid: game_label(appid, rec_names),
            key="rec_select",
        )

        n_recs = st.slider("Cantidad de recomendaciones", 5, 20, 10)

        if st.button("Buscar juegos similares"):
            with st.spinner("Calculando similitudes..."):
                recs = get_recommendations(juego_base_id, n=n_recs)

            if recs.empty:
                st.warning("No se encontraron recomendaciones.")
            else:
                base_row = df_all[df_all["appid"].astype(int) == int(juego_base_id)].iloc[0]
                st.markdown(
                    f"**Juego base:** {base_row['name']} · AppID `{int(juego_base_id)}` · "
                    f"Género: `{base_row['genres']}` · "
                    f"Precio: ${base_row['price']:.2f} · "
                    f"Review: {base_row['review_score']:.1f}%"
                )
                st.divider()

                fig_rec = px.bar(
                    recs.sort_values("similitud (%)"),
                    x="similitud (%)",
                    y="name",
                    orientation="h",
                    color="valor_score",
                    color_continuous_scale="Greens",
                    labels={"name": "", "similitud (%)": "Similitud (%)"},
                    hover_data={"price": True, "review_score": True, "genres": True, "appid": True},
                )
                fig_rec.update_layout(
                    height=400,
                    margin=dict(l=0, r=0, t=0, b=0),
                    coloraxis_showscale=True,
                )
                st.plotly_chart(fig_rec, use_container_width=True)

                st.dataframe(recs, use_container_width=True)

    st.divider()
    st.subheader("Recomendaciones por preferencias")
    st.caption("No tenés un juego en mente — describí lo que buscás")

    p1, p2, p3 = st.columns(3)
    pref_genero = p1.selectbox("Género preferido", ["Cualquiera"] + generos_opts)
    pref_precio = p2.slider(
        "Precio máximo (USD)",
        min_value=float(precio_lo),
        max_value=float(precio_hi),
        value=float(min(20, precio_hi)),
    )
    pref_playtime = p3.slider(
        "Mínimo de horas promedio",
        min_value=float(play_lo),
        max_value=float(play_hi),
        value=float(min(5, play_hi)),
    )

    if st.button("Buscar por preferencias"):
        df_pref = query(
            PREFERENCES_SELECT,
            params=preferences_query_params(pref_precio, pref_playtime),
            db_path=_db_path(),
        )
        df_pref = filter_by_preferences(
            df_pref,
            pref_genero,
            pref_precio,
            pref_playtime,
            limit=15,
        )

        if df_pref.empty:
            st.info("No hay juegos con esas preferencias. Probá relajar los filtros.")
        else:
            st.dataframe(df_pref, use_container_width=True)

# ================================================================
# TAB 4 — Evolución histórica
# ================================================================
with tab4:
    st.subheader("Evolución histórica del catálogo de Steam")
    st.caption(
        "Los lanzamientos cuentan todos los juegos del año. "
        "Los promedios de reseñas usan `review_score IS NOT NULL` y `total_ratings >= 50`."
    )

    df_evol = load_evolucion()

    fig_evol1 = px.area(
        df_evol,
        x="release_year",
        y="lanzamientos",
        labels={"release_year": "Año", "lanzamientos": "Juegos lanzados"},
        title="Crecimiento del catálogo de Steam por año",
        color_discrete_sequence=["#5b8db8"],
    )
    fig_evol1.update_traces(line_width=2)
    fig_evol1.update_layout(height=300, margin=dict(l=0, r=0, t=40, b=0))
    st.plotly_chart(fig_evol1, use_container_width=True)

    col_e1, col_e2 = st.columns(2)

    with col_e1:
        fig_evol2 = px.line(
            df_evol,
            x="release_year",
            y="review_promedio",
            labels={"release_year": "Año", "review_promedio": "Review score (%)"},
            title="Review score promedio por año",
            markers=True,
            color_discrete_sequence=["#4a9e6b"],
        )
        if df_evol["review_promedio"].notna().any():
            fig_evol2.add_hline(
                y=df_evol["review_promedio"].mean(),
                line_dash="dash",
                line_color="gray",
                annotation_text="Promedio",
            )
        fig_evol2.update_layout(height=300, margin=dict(l=0, r=0, t=40, b=0))
        st.plotly_chart(fig_evol2, use_container_width=True)

    with col_e2:
        fig_evol3 = px.line(
            df_evol,
            x="release_year",
            y="precio_promedio",
            labels={"release_year": "Año", "precio_promedio": "Precio promedio (USD)"},
            title="Precio promedio de juegos de pago por año",
            markers=True,
            color_discrete_sequence=["#e07b39"],
        )
        fig_evol3.update_layout(height=300, margin=dict(l=0, r=0, t=40, b=0))
        st.plotly_chart(fig_evol3, use_container_width=True)

    st.subheader("Tabla de evolución")
    st.dataframe(
        df_evol.rename(
            columns={
                "release_year": "Año",
                "lanzamientos": "Lanzamientos",
                "review_promedio": "Review promedio (%)",
                "precio_promedio": "Precio promedio (USD)",
                "playtime_promedio": "Playtime promedio (h)",
                "ratings_totales": "Reviews totales",
            }
        ),
        use_container_width=True,
        height=300,
    )

# ================================================================
# TAB 5 — Géneros
# ================================================================
with tab5:
    st.subheader("Comparativa entre géneros")
    st.caption("Cada juego multigénero suma en todos sus géneros, separados por `;`.")

    df_gen = load_generos_overview()
    metrica = st.radio(
        "Ver por",
        ["review_promedio", "precio_promedio", "playtime_promedio", "valor_promedio"],
        horizontal=True,
        format_func=lambda x: {
            "review_promedio": "Review score",
            "precio_promedio": "Precio promedio",
            "playtime_promedio": "Playtime promedio",
            "valor_promedio": "Valor score",
        }[x],
    )

    fig_gen = px.bar(
        df_gen.sort_values(metrica),
        x=metrica,
        y="genres",
        orientation="h",
        color=metrica,
        color_continuous_scale="Blues",
        labels={"genres": "", metrica: metrica.replace("_", " ").title()},
        hover_data={"total_juegos": True},
    )
    fig_gen.update_layout(
        margin=dict(l=0, r=0, t=10, b=0),
        height=440,
        coloraxis_showscale=False,
    )
    st.plotly_chart(fig_gen, use_container_width=True)

    st.subheader("Tabla comparativa completa")
    st.dataframe(
        df_gen.rename(
            columns={
                "genres": "Género",
                "total_juegos": "Juegos",
                "review_promedio": "Review (%)",
                "precio_promedio": "Precio (USD)",
                "playtime_promedio": "Playtime (h)",
                "valor_promedio": "Valor score",
            }
        ),
        use_container_width=True,
    )

# ================================================================
# TAB 6 — Desarrolladoras
# ================================================================
with tab6:
    st.subheader("Ranking de desarrolladoras")
    st.caption(
        "Mínimo 5 juegos publicados · al menos 50 reviews por juego · nombres separados por `;`"
    )

    df_dev = load_desarrolladoras()
    fig_dev = px.bar(
        df_dev.sort_values("review_promedio"),
        x="review_promedio",
        y="developer",
        orientation="h",
        color="juegos_publicados",
        color_continuous_scale="Purples",
        labels={
            "review_promedio": "Review score promedio (%)",
            "developer": "",
            "juegos_publicados": "Juegos",
        },
        hover_data={"juegos_publicados": True, "ratings_totales": True},
    )
    fig_dev.update_layout(margin=dict(l=0, r=0, t=10, b=0), height=580)
    st.plotly_chart(fig_dev, use_container_width=True)

    st.dataframe(
        df_dev.rename(
            columns={
                "developer": "Desarrolladora",
                "juegos_publicados": "Juegos",
                "review_promedio": "Review promedio (%)",
                "ratings_totales": "Reviews totales",
            }
        ),
        use_container_width=True,
    )
