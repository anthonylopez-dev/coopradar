"""Registro de los archivos descargados del portal y de su carga a DuckDB."""

from datetime import datetime

import duckdb

TABLA = "raw.manifiesto_archivos"


def crear(con: duckdb.DuckDBPyConnection) -> None:
    con.execute("create schema if not exists raw")
    con.execute(
        f"""
        create table if not exists {TABLA} (
            base varchar not null,
            periodo varchar not null,
            nombre_archivo varchar not null,
            url varchar,
            sha256 varchar not null,
            bytes bigint not null,
            etag varchar,
            ultima_modificacion timestamp,
            descargado_en timestamp not null,
            cargado_en timestamp,
            filas_cargadas bigint,
            estado varchar not null,
            primary key (base, periodo)
        )
        """
    )


def _como_dicts(cursor: duckdb.DuckDBPyConnection) -> list[dict]:
    columnas = [d[0] for d in cursor.description]
    return [dict(zip(columnas, fila, strict=True)) for fila in cursor.fetchall()]


def buscar(con: duckdb.DuckDBPyConnection, base: str, periodo: str) -> dict | None:
    filas = _como_dicts(
        con.execute(f"select * from {TABLA} where base = ? and periodo = ?", [base, periodo])
    )
    return filas[0] if filas else None


def existe_sha256(con: duckdb.DuckDBPyConnection, base: str, sha256: str) -> bool:
    consulta = f"select count(*) from {TABLA} where base = ? and sha256 = ?"
    return con.execute(consulta, [base, sha256]).fetchone()[0] > 0


def registrar_descarga(
    con: duckdb.DuckDBPyConnection,
    *,
    base: str,
    periodo: str,
    nombre_archivo: str,
    url: str | None,
    sha256: str,
    bytes_: int,
    etag: str | None,
    ultima_modificacion: datetime | None,
) -> None:
    con.execute(
        f"""
        insert or replace into {TABLA}
        values (?, ?, ?, ?, ?, ?, ?, ?, current_timestamp, null, null, 'descargado')
        """,
        [base, periodo, nombre_archivo, url, sha256, bytes_, etag, ultima_modificacion],
    )


def pendientes(con: duckdb.DuckDBPyConnection) -> list[dict]:
    """Archivos descargados que aún no se cargan o cuya carga falló."""
    return _como_dicts(
        con.execute(
            f"select * from {TABLA} where estado in ('descargado', 'error') order by base, periodo"
        )
    )


def marcar_cargado(con: duckdb.DuckDBPyConnection, base: str, periodo: str, filas: int) -> None:
    con.execute(
        f"""
        update {TABLA}
        set estado = 'cargado', cargado_en = current_timestamp, filas_cargadas = ?
        where base = ? and periodo = ?
        """,
        [filas, base, periodo],
    )


def marcar_error(con: duckdb.DuckDBPyConnection, base: str, periodo: str) -> None:
    con.execute(
        f"update {TABLA} set estado = 'error' where base = ? and periodo = ?", [base, periodo]
    )
