# Steam Value Analyzer

Proyecto end-to-end de análisis de datos sobre el catálogo de Steam. Responde una pregunta concreta: **¿qué juegos realmente valen su precio?**

Forma parte de un portafolio de Data Analyst. Cubre el pipeline completo: obtención de datos → SQL → análisis en Python → dashboard interactivo.

El código vive en la subcarpeta `steam-analysis/` del repositorio `Hnnno/steam-analysis`.

---

## Metas del proyecto

Estado actual: **v4 implementada** (pipeline, análisis, dashboard, Steam API y recomendador). El deploy público depende de generar `steam.db` y configurar Streamlit Cloud como se indica más abajo.

### v1 — Pipeline base
- [x] Estructura del repositorio definida
- [x] Script de limpieza y carga a SQLite (`01_cleaning.ipynb`)
- [x] Análisis exploratorio con SQL + Python (`02_analysis.ipynb`)
- [x] Dashboard básico funcional en Streamlit (`app.py`)

### v2 — Análisis más profundo
- [x] Análisis de tendencias por año de lanzamiento
- [x] Comparativa entre géneros: precio, playtime y reviews
- [x] Ranking de desarrolladoras por review score histórico
- [x] Métrica compuesta de "valor": combina precio, playtime y reviews

### v3 — Dashboard completo
- [x] Filtros por género, año y rango de precio
- [x] Vista de detalle por juego individual
- [x] Gráfico de evolución histórica de lanzamientos
- [ ] Deploy en Streamlit Cloud con URL pública (requiere publicar `steam.db`; ver sección Deploy)

### v4 — Extensiones
- [x] Integrar datos en tiempo real desde la Steam API (precio actual, imagen, descripción)
- [x] Modelo de recomendación basado en géneros, playtime y review score (cosine similarity)
- [x] Comparativa de precio del dataset vs precio actual en Steam

---

## Dataset

- **Fuente:** [Kaggle — Steam Store Games](https://www.kaggle.com/datasets/nikdavis/steam-store-games)
- **Archivo:** `steam.csv` (~27.000 juegos)
- **Columnas clave:** `name`, `price`, `genres`, `positive_ratings`, `negative_ratings`, `average_playtime`, `release_date`
- **Playtime:** SteamSpy informa minutos. La limpieza convierte `average_playtime` y `median_playtime` a **horas** (`/ 60`) para que "horas por dólar" y las etiquetas coincidan.
- **Géneros y desarrolladoras:** vienen separados por `;`. El análisis explota esos campos para no tratar `Action;Indie` como un género distinto de `Action`.

> Descargar `steam.csv` y colocarlo en `steam-analysis/data/raw/` antes de ejecutar los notebooks.

---

## Estructura

```
steam-analysis/                 # raíz del repo
├── steam-analysis/             # código del proyecto
│   ├── data/
│   │   ├── raw/                # steam.csv (descargar desde Kaggle)
│   │   └── clean/              # steam.db (generado por 01_cleaning.ipynb)
│   ├── notebooks/
│   │   ├── 01_cleaning.ipynb
│   │   └── 02_analysis.ipynb
│   ├── steam_analysis/         # limpieza, métricas, API y recomendador
│   ├── tests/                  # pytest con fixtures sintéticos
│   ├── img/                    # gráficos exportados
│   ├── app.py                  # dashboard Streamlit
│   ├── requirements.txt
│   └── README.md
└── .github/workflows/ci.yml
```

Las carpetas `data/raw/`, `data/clean/` e `img/` se versionan con `.gitkeep`. Los CSV, las bases SQLite y las imágenes generadas quedan fuera de git.

---

## Cómo ejecutar

```bash
# Desde la raíz del repositorio
cd steam-analysis

# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Colocar steam.csv en data/raw/

# 3. Ejecutar notebooks en orden
jupyter notebook notebooks/01_cleaning.ipynb
jupyter notebook notebooks/02_analysis.ipynb

# 4. Lanzar el dashboard
streamlit run app.py
```

Desde la raíz del repo también podés usar:

```bash
streamlit run steam-analysis/app.py
```

Si `data/clean/steam.db` no existe o no tiene la tabla `games`, el dashboard muestra instrucciones para generar la base en lugar de fallar con `no such table: games`.

### Tests

```bash
cd steam-analysis
pip install -r requirements-dev.txt
ruff check .
pytest
```

---

## Preguntas que responde el proyecto

- ¿Qué géneros tienen mejor review score promedio?
- ¿Cuáles son los juegos con más horas de juego por dólar?
- ¿Hay correlación entre precio y calidad percibida?
- ¿Qué año tuvo los mejores lanzamientos?
- ¿Los juegos gratuitos tienen peores reviews que los de pago?
- ¿Qué desarrolladora tiene el mejor promedio histórico?

---

## Deploy en Streamlit Cloud

1. Subí el repositorio a GitHub. No hace falta commitear `steam.csv` ni `steam.db`.
2. Generá la base **antes** del deploy:
   - Descargá `steam.csv` de Kaggle.
   - Ejecutá `steam-analysis/notebooks/01_cleaning.ipynb`.
   - El notebook crea `steam-analysis/data/clean/steam.db`.
3. Streamlit Cloud no corre los notebooks ni descarga Kaggle por su cuenta. Para que el dashboard encuentre la base:
   - subí `steam.db` a un almacenamiento externo (por ejemplo Google Drive) y descargalo al inicio de `app.py`, **o**
   - versioná `steam.db` solo si el tamaño lo permite (hoy está en `.gitignore`), **o**
   - migrá la tabla `games` a una base remota.
4. Entrá a [share.streamlit.io](https://share.streamlit.io) e iniciá sesión con GitHub.
5. **New app** → seleccioná el repo → archivo principal: `steam-analysis/app.py`.
6. Click en **Deploy**.

`app.py` resuelve las rutas con `Path(__file__).resolve().parent`, así que funciona aunque el working directory de Streamlit Cloud sea la raíz del repositorio.

---

## Tecnologías

- Python 3.10+
- pandas · numpy · matplotlib · seaborn · plotly
- SQLite (via `sqlite3`)
- Streamlit
- pytest · ruff

---

## Autor

Proyecto de portafolio personal. Datos públicos de [Kaggle](https://www.kaggle.com).
