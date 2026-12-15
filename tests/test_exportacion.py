from pathlib import Path

import duckdb
import pytest

from coopradar.exportacion import exportar


def test_exporta_cada_tabla_de_marts(tmp_path: Path) -> None:
    con = duckdb.connect()
    con.execute("create schema marts")
    con.execute("create table marts.dim_segmento as select 'SEGMENTO 1' as segmento")
    con.execute("create table marts.agg_x as select 1 as a union all select 2")
    con.execute("create table main.fuera_de_marts as select 1 as a")

    archivos = exportar(con, tmp_path / "marts")

    assert [a.name for a in archivos] == ["agg_x.parquet", "dim_segmento.parquet"]
    filas = con.execute(
        f"select count(*) from read_parquet('{(tmp_path / 'marts' / 'agg_x.parquet').as_posix()}')"
    ).fetchall()
    assert filas == [(2,)]


def test_sin_marts_falla_con_mensaje_claro(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="dbt build"):
        exportar(duckdb.connect(), tmp_path)
