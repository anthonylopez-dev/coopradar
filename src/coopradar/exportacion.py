"""Exportación de los marts de DuckDB a Parquet para Power BI."""

import logging
from pathlib import Path

import duckdb

log = logging.getLogger(__name__)

ESQUEMA_MARTS = "marts"


def exportar(con: duckdb.DuckDBPyConnection, dir_marts: Path) -> list[Path]:
    """Escribe cada tabla del esquema marts como <dir_marts>/<tabla>.parquet."""
    tablas = [
        fila[0]
        for fila in con.execute(
            "select table_name from information_schema.tables "
            "where table_schema = ? order by table_name",
            [ESQUEMA_MARTS],
        ).fetchall()
    ]
    if not tablas:
        raise RuntimeError("No hay tablas en el esquema marts: ejecuta dbt build antes de exportar")
    dir_marts.mkdir(parents=True, exist_ok=True)
    archivos = []
    for tabla in tablas:
        destino = dir_marts / f"{tabla}.parquet"
        ruta_sql = destino.as_posix().replace("'", "''")
        con.execute(
            f"copy {ESQUEMA_MARTS}.{tabla} to '{ruta_sql}' (format parquet, compression zstd)"
        )
        log.info("Exportado %s", destino.name)
        archivos.append(destino)
    return archivos
