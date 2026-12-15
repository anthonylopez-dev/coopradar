"""Línea de comandos: python -m coopradar <comando>."""

import argparse
import os
import subprocess
from datetime import UTC, datetime

import duckdb

from coopradar import __version__, carga, config, exportacion, extraccion
from coopradar.utils_log import configurar_log


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="coopradar",
        description=(
            "Pipeline de indicadores financieros y de riesgo de las cooperativas de ahorro "
            "y crédito del Ecuador, con datos públicos de la SEPS."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    comandos = parser.add_subparsers(dest="comando", metavar="comando")
    comandos.add_parser("extraer", help="descarga archivos nuevos y actualiza el manifiesto")
    comandos.add_parser("cargar", help="carga los archivos pendientes a DuckDB (esquema raw)")
    comandos.add_parser("exportar", help="exporta los marts a Parquet y los JSON de exports/web")
    comandos.add_parser("todo", help="extraer, cargar, dbt build y exportar")
    return parser


def conectar() -> duckdb.DuckDBPyConnection:
    config.RUTA_DB.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(config.RUTA_DB))


def extraer_y_cargar(extraer: bool, cargar: bool) -> None:
    with conectar() as con:
        if extraer:
            sesion = extraccion.crear_sesion(config.USER_AGENT)
            extraccion.extraer(
                con, sesion, config.DIR_RAW, config.URL_ESTADISTICAS, config.PAUSA_SEGUNDOS
            )
        if cargar:
            carga.cargar(con, config.DIR_RAW)


def construir_con_dbt() -> None:
    """dbt deps, seed y build; la conexión a DuckDB debe estar cerrada."""
    carpeta = str(config.RAIZ / "dbt")
    for comando in ("deps", "seed", "build"):
        subprocess.run(
            ["dbt", comando, "--project-dir", carpeta, "--profiles-dir", carpeta],
            check=True,
            env={**os.environ, "COOPRADAR_DB": str(config.RUTA_DB)},
        )


def exportar() -> None:
    with conectar() as con:
        exportacion.exportar(con, config.DIR_DATOS / "marts")
        exportacion.exportar_web(con, config.DIR_WEB, __version__, datetime.now(UTC))


def main(argv: list[str] | None = None) -> int:
    parser = construir_parser()
    argumentos = parser.parse_args(argv)
    if argumentos.comando is None:
        parser.print_help()
        return 0
    configurar_log()
    if argumentos.comando in ("extraer", "cargar", "todo"):
        extraer_y_cargar(
            extraer=argumentos.comando in ("extraer", "todo"),
            cargar=argumentos.comando in ("cargar", "todo"),
        )
    if argumentos.comando == "todo":
        construir_con_dbt()
    if argumentos.comando in ("exportar", "todo"):
        exportar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
