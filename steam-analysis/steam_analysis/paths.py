"""Rutas del proyecto, independientes del directorio de trabajo."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_CLEAN = PROJECT_ROOT / "data" / "clean"
IMG_DIR = PROJECT_ROOT / "img"
DB_PATH = DATA_CLEAN / "steam.db"
RAW_CSV = DATA_RAW / "steam.csv"


def ensure_output_dirs() -> None:
    """Crea las carpetas de datos e imágenes si todavía no existen."""
    for path in (DATA_RAW, DATA_CLEAN, IMG_DIR):
        path.mkdir(parents=True, exist_ok=True)
