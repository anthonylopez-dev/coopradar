"""Rutas y parámetros del proyecto, leídos del entorno o del archivo .env."""

import os
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parents[2]
load_dotenv(RAIZ / ".env")


def _resolver(valor: str, base: Path) -> Path:
    ruta = Path(valor)
    return ruta if ruta.is_absolute() else (base / ruta).resolve()


DIR_DATOS = _resolver(os.getenv("COOPRADAR_DATA_DIR", "data"), RAIZ)
DIR_RAW = DIR_DATOS / "raw"
# Exportaciones livianas para el portafolio web; sí se versionan.
DIR_WEB = RAIZ / "exports" / "web"
# COOPRADAR_DB se interpreta relativa a dbt/, igual que en dbt/profiles.yml
RUTA_DB = _resolver(os.getenv("COOPRADAR_DB", "../data/coopradar.duckdb"), RAIZ / "dbt")
URL_ESTADISTICAS = os.getenv(
    "SEPS_URL_ESTADISTICAS", "https://estadisticas.seps.gob.ec/index.php/estadisticas-sfps/"
)
USER_AGENT = os.getenv("HTTP_USER_AGENT", "coopradar/0.1 (proyecto academico de analisis de datos)")
PAUSA_SEGUNDOS = float(os.getenv("HTTP_PAUSA_SEGUNDOS", "2"))
