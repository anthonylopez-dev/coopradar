"""Línea de comandos: python -m coopradar <comando>."""

import argparse

import duckdb

from coopradar import __version__, carga, config, extraccion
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
    return parser


def conectar() -> duckdb.DuckDBPyConnection:
    config.RUTA_DB.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(config.RUTA_DB))


def main(argv: list[str] | None = None) -> int:
    parser = construir_parser()
    argumentos = parser.parse_args(argv)
    if argumentos.comando is None:
        parser.print_help()
        return 0
    configurar_log()
    with conectar() as con:
        if argumentos.comando == "extraer":
            sesion = extraccion.crear_sesion(config.USER_AGENT)
            extraccion.extraer(
                con, sesion, config.DIR_RAW, config.URL_ESTADISTICAS, config.PAUSA_SEGUNDOS
            )
        elif argumentos.comando == "cargar":
            carga.cargar(con, config.DIR_RAW)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
