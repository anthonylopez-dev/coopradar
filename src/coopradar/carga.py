"""Carga de los archivos descargados al esquema raw de DuckDB, sin transformar valores."""

import hashlib
import logging
import re
import tempfile
import unicodedata
import zipfile
from datetime import datetime
from pathlib import Path

import duckdb

from coopradar import manifiesto

log = logging.getLogger(__name__)

# Columnas esperadas de cada base, ya normalizadas. Cualquier otra estructura detiene la carga.
COLUMNAS = {
    "estados_financieros": (
        "fecha_de_corte",
        "segmento",
        "ruc",
        "razon_social",
        "cuenta",
        "descripcion_cuenta",
        "saldo_usd",
    ),
    "volumen_credito": (
        "tipo_operacion",
        "estado_operacion",
        "segmento",
        "codigo_actividad_economica",
        "actividad_economica_seccion",
        "actividad_economica_division",
        "actividad_economica_grupo",
        "actividad_economica_clase",
        "actividad_economica_subclase",
        "actividad_economica",
        "canton",
        "codigo_dpa",
        "parroquia",
        "provincia",
        "fecha_de_corte",
        "tipo_credito_general",
        "instruccion",
        "sexo",
        "destino_financiero",
        "rango_edad",
        "rango_monto_credito_concedido",
        "rango_plazo_original_concesion",
        "tipo_persona",
        "tipo_de_credito",
        "nro_sujetos_credito",
        "nro_operaciones",
        "monto_concedido_usd",
    ),
}
# Encabezados que la SEPS escribe distinto en algunos años, normalizados y sin guiones bajos.
ALIAS = {"codigdpa": "codigo_dpa"}
EXTENSIONES_DATOS = {".txt", ".csv"}


def normalizar_columna(nombre: str) -> str:
    """'SALDO (USD)' y 'SALDO_USD' pasan a 'saldo_usd'."""
    ascii_ = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", ascii_.lower()).strip("_")


def columna_canonica(base: str, nombre: str) -> str:
    """Nombre esperado de una columna: 'FECHADECORTE' y 'FECHA DE CORTE' dan 'fecha_de_corte'."""
    normalizada = normalizar_columna(nombre)
    clave = normalizada.replace("_", "")
    canonicas = {c.replace("_", ""): c for c in COLUMNAS[base]}
    canonicas |= {alias: c for alias, c in ALIAS.items() if c in COLUMNAS[base]}
    return canonicas.get(clave, normalizada)


def detectar_separador(ruta: Path) -> str:
    with ruta.open(encoding="utf-8-sig") as archivo:
        cabecera = archivo.readline()
    if "\t" in cabecera:
        return "\t"
    if ";" in cabecera:
        return ";"
    raise ValueError(f"{ruta.name}: no se reconoce el separador de la cabecera {cabecera!r}")


def sha256_de(ruta: Path) -> str:
    sha = hashlib.sha256()
    with ruta.open("rb") as archivo:
        for bloque in iter(lambda: archivo.read(1 << 20), b""):
            sha.update(bloque)
    return sha.hexdigest()


def archivos_de_datos(ruta: Path, destino: Path) -> list[Path]:
    """Archivos de texto de un zip, incluidos los de zips anidados."""
    if ruta.suffix.lower() != ".zip":
        return [ruta]
    with zipfile.ZipFile(ruta) as zip_:
        zip_.extractall(destino)
    while internos := [p for p in destino.rglob("*") if p.suffix.lower() == ".zip"]:
        for interno in internos:
            with zipfile.ZipFile(interno) as zip_:
                zip_.extractall(interno.with_name(interno.stem))
            interno.unlink()
    datos = sorted(p for p in destino.rglob("*") if p.suffix.lower() in EXTENSIONES_DATOS)
    if not datos:
        raise ValueError(f"{ruta.name}: el zip no contiene archivos .txt ni .csv")
    return datos


def crear_tabla(con: duckdb.DuckDBPyConnection, base: str) -> None:
    columnas = ", ".join(f"{c} varchar" for c in COLUMNAS[base])
    con.execute("create schema if not exists raw")
    con.execute(
        f"create table if not exists raw.{base} "
        f"({columnas}, _archivo varchar, _sha256 varchar, _cargado_en timestamp)"
    )


def cargar_archivo(
    con: duckdb.DuckDBPyConnection, base: str, ruta: Path, sha256: str, cargado_en: datetime
) -> int:
    origen = (
        f"read_csv('{ruta.as_posix().replace("'", "''")}', "
        f"delim='{detectar_separador(ruta)}', header=true, all_varchar=true, quote='\"')"
    )
    originales = [fila[0] for fila in con.execute(f"describe select * from {origen}").fetchall()]
    normalizadas = [columna_canonica(base, c) for c in originales]
    if sorted(normalizadas) != sorted(COLUMNAS[base]):
        raise ValueError(
            f"{ruta.name}: columnas {normalizadas}, se esperaban {list(COLUMNAS[base])}"
        )
    seleccion = ", ".join(f'"{o}" as {n}' for o, n in zip(originales, normalizadas, strict=True))
    return con.execute(
        f"insert into raw.{base} by name "
        f"select {seleccion}, ? as _archivo, ? as _sha256, ? as _cargado_en from {origen}",
        [ruta.name, sha256, cargado_en],
    ).fetchone()[0]


def registrar_manuales(con: duckdb.DuckDBPyConnection, dir_raw: Path) -> None:
    """Plan B: archivos puestos a mano en data/raw/<base>/manual/."""
    for base in COLUMNAS:
        carpeta = dir_raw / base / "manual"
        if not carpeta.is_dir():
            continue
        for ruta in sorted(carpeta.iterdir()):
            if ruta.suffix.lower() not in EXTENSIONES_DATOS | {".zip"}:
                continue
            sha256 = sha256_de(ruta)
            if manifiesto.existe_sha256(con, base, sha256):
                continue
            log.info("Registrando archivo manual %s", ruta)
            manifiesto.registrar_descarga(
                con,
                base=base,
                periodo=f"manual/{ruta.name}",
                nombre_archivo=ruta.name,
                url=None,
                sha256=sha256,
                bytes_=ruta.stat().st_size,
                etag=None,
                ultima_modificacion=None,
            )


def cargar(con: duckdb.DuckDBPyConnection, dir_raw: Path) -> int:
    """Carga los archivos pendientes del manifiesto. Devuelve el total de filas insertadas."""
    manifiesto.crear(con)
    registrar_manuales(con, dir_raw)
    total = 0
    for registro in manifiesto.pendientes(con):
        base, periodo = registro["base"], registro["periodo"]
        carpeta = dir_raw / base / ("manual" if registro["url"] is None else "")
        ruta = carpeta / registro["nombre_archivo"]
        crear_tabla(con, base)
        en_transaccion = False
        try:
            with tempfile.TemporaryDirectory() as temporal:
                archivos = archivos_de_datos(ruta, Path(temporal))
                con.begin()
                en_transaccion = True
                # Borra la versión anterior de este archivo y las de archivos reemplazados.
                con.execute(
                    f"delete from raw.{base} where _sha256 = ? or _sha256 not in "
                    f"(select sha256 from {manifiesto.TABLA} where base = ?)",
                    [registro["sha256"], base],
                )
                cargado_en = datetime.now()
                filas = sum(
                    cargar_archivo(con, base, archivo, registro["sha256"], cargado_en)
                    for archivo in archivos
                )
                manifiesto.marcar_cargado(con, base, periodo, filas)
                con.commit()
                en_transaccion = False
        except Exception:
            if en_transaccion:
                con.rollback()
            manifiesto.marcar_error(con, base, periodo)
            log.exception("Falló la carga de %s %s (%s)", base, periodo, ruta.name)
            raise
        log.info("%s %s: %d filas desde %s", base, periodo, filas, ruta.name)
        total += filas
    log.info("Filas cargadas: %d", total)
    return total
