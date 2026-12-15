"""Línea de comandos: python -m coopradar <comando>."""

import argparse
import logging
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

import duckdb

from coopradar import __version__, carga, config, exportacion, extraccion, publicacion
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
    comandos.add_parser(
        "publicar", help="sube los Parquet al release datos-latest y versiona exports/web en main"
    )
    comandos.add_parser(
        "mensual", help="todo y publicar, con log en data/logs (para la tarea programada)"
    )
    comandos.add_parser(
        "documentar", help="compila el informe y los dbt docs y los publica en GitHub Pages"
    )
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


def ejecutable_dbt() -> str:
    """dbt del mismo entorno que este Python, aunque el entorno no esté activado (tarea
    programada); si no está ahí, el del PATH."""
    entorno = Path(sys.executable).parent
    rutas = [entorno, entorno / "Scripts", entorno / "bin"]
    encontrado = shutil.which(
        "dbt", path=os.pathsep.join([*map(str, rutas), os.environ.get("PATH", "")])
    )
    if encontrado is None:
        raise FileNotFoundError("No se encontró dbt en el entorno ni en el PATH")
    return encontrado


def construir_con_dbt() -> None:
    """dbt deps, seed y build; la conexión a DuckDB debe estar cerrada."""
    for comando in ("deps", "seed", "build"):
        ejecutar_dbt(comando)


def ejecutar_dbt(*argumentos: str) -> None:
    """Corre un comando de dbt. La salida va al log, para que una ejecución programada deje
    registro de qué test falló."""
    carpeta = str(config.RAIZ / "dbt")
    log = logging.getLogger("coopradar.dbt")
    resultado = subprocess.run(
        [
            ejecutable_dbt(),
            "--no-use-colors",
            *argumentos,
            "--project-dir",
            carpeta,
            "--profiles-dir",
            carpeta,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env={**os.environ, "COOPRADAR_DB": str(config.RUTA_DB)},
    )
    for linea in (resultado.stdout + resultado.stderr).splitlines():
        if linea.strip():
            log.info(linea)
    if resultado.returncode != 0:
        raise RuntimeError(f"dbt {' '.join(argumentos)} falló (código {resultado.returncode})")


def documentar() -> None:
    """Compila el informe y la documentación de dbt y los publica en GitHub Pages."""
    publicacion.verificar_rama(config.RAIZ)
    ejecutar_dbt("docs", "generate", "--static")
    quarto = shutil.which("quarto")
    if quarto is None:
        raise FileNotFoundError("No se encontró Quarto en el PATH")
    # Los análisis van primero: guardan en data/resultados las cifras que cita el informe.
    # QUARTO_PYTHON: el código de ambos corre con el Python de este entorno.
    for proyecto in ("analisis", "informe"):
        subprocess.run(
            [quarto, "render", str(config.RAIZ / proyecto)],
            check=True,
            env={**os.environ, "QUARTO_PYTHON": sys.executable},
        )
    compilado = config.RAIZ / "informe" / "_site"
    with tempfile.TemporaryDirectory() as temporal:
        sitio = Path(temporal)
        publicacion.armar_sitio(
            sitio,
            compilado / "informe.html",
            compilado / "informe.pdf",
            config.RAIZ / "dbt" / "target" / "static_index.html",
        )
        publicacion.publicar_sitio(config.RAIZ, sitio)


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
    comando = argumentos.comando
    archivo_log = None
    if comando == "mensual":
        archivo_log = config.DIR_DATOS / "logs" / f"mensual_{datetime.now():%Y%m%d_%H%M%S}.log"
    configurar_log(archivo=archivo_log)
    completo = comando in ("todo", "mensual")
    try:
        if comando in ("extraer", "cargar") or completo:
            extraer_y_cargar(
                extraer=comando == "extraer" or completo, cargar=comando == "cargar" or completo
            )
        if completo:
            construir_con_dbt()
        if comando == "exportar" or completo:
            exportar()
        if comando in ("publicar", "mensual"):
            publicacion.publicar(config.RAIZ, config.DIR_DATOS / "marts", config.DIR_WEB)
        if comando == "documentar":
            documentar()
    except Exception:
        logging.getLogger("coopradar").exception("El comando %s falló", comando)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
