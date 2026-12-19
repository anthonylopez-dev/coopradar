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


def _marts_minimos() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("create schema marts")
    con.execute(
        "create table marts.agg_indicadores_sistema_mes as select "
        "date '2026-10-31' as fecha_corte, "
        "206 as entidades, 0.0791::double as morosidad, 10.0 as morosidad_numerador, "
        "126.4 as morosidad_denominador"
    )
    con.execute(
        "create table marts.agg_indicadores_segmento_mes as select "
        "date '2026-10-31' as fecha_corte, "
        "'SEGMENTO 1' as segmento, 44 as entidades, 0.0820::double as morosidad, "
        "1.0 as morosidad_numerador, 12.2 as morosidad_denominador"
    )
    con.execute(
        "create table marts.fct_concentracion as select date '2026-10-31' as fecha_corte, "
        "'SISTEMA' as ambito, 355.2 as hhi_activo"
    )
    con.execute(
        "create table marts.dim_tipo_credito as select * from (values "
        "('Consumo', 'consumo'), ('Microcrédito minorista', 'microcredito')) "
        "as t(tipo_credito, categoria)"
    )
    cartera = "CARTERA DE CREDITOS(cuenta 14, excepto tarjetas de crédito)"
    con.execute(
        "create table marts.fct_volumen_credito as select * from (values "
        f"(date '2026-10-31', '{cartera}', 'Consumo', 300.0::decimal(18,2), 3), "
        f"(date '2026-10-31', '{cartera}', 'Microcrédito minorista', 100.0::decimal(18,2), 2), "
        "(date '2026-10-31', 'DIFERIMIENTO', 'Consumo', 999.0::decimal(18,2), 9)) "
        "as t(fecha_corte, tipo_operacion, tipo_credito, monto_concedido, nro_operaciones)"
    )
    con.execute(
        "create table marts.fct_puntaje_camel as select * from (values "
        "(date '2026-10-31', 'SEGMENTO 1', '0190000000001', 3, 2.5), "
        "(date '2026-10-31', 'SEGMENTO 1', '0190000000002', 0, 3.5)) "
        "as t(fecha_corte, segmento, ruc, indicadores_en_rojo, puntaje_compuesto)"
    )
    con.execute(
        "create table marts.fct_sensibilidad_solvencia as select date '2026-10-31' as fecha_corte, "
        "'SEGMENTO 1' as segmento, 'severo' as escenario, 44 as entidades, 0.12 as solvencia, "
        "0.09 as solvencia_estresada, 0.0969 as solvencia_p10_historico, "
        "0 as entidades_patrimonio_negativo, 24 as entidades_bajo_p10_historico"
    )
    con.execute("create schema seeds")
    con.execute(
        "create table seeds.escenarios_sensibilidad as select * from (values "
        "('moderado', 2), ('severo', 5)) as t(escenario, aumento_morosidad_pp)"
    )
    con.execute("create table marts.fct_saldos_mensuales as select * from range(5) as t(fila)")
    con.execute(
        "create table marts.dim_entidad as select * from (values "
        "('0190000000001'), ('0190000000002')) as t(ruc)"
    )
    con.execute("create schema raw")
    con.execute("create table raw.volumen_credito as select * from range(3) as t(fila)")
    return con


def test_exportar_web_solo_agregados(tmp_path: Path) -> None:
    import json
    from datetime import UTC, datetime

    from coopradar.exportacion import exportar_web

    archivos = exportar_web(_marts_minimos(), tmp_path, "0.1.0", datetime(2026, 12, 22, tzinfo=UTC))

    assert sorted(a.name for a in archivos) == [
        "concentracion.json",
        "credito_composicion.json",
        "indicadores_segmento.json",
        "indicadores_sistema.json",
        "metadatos.json",
        "riesgos_resumen.json",
    ]
    sistema = json.loads((tmp_path / "indicadores_sistema.json").read_text(encoding="utf-8"))
    assert sistema == [{"fecha_corte": "2026-10-31", "entidades": 206, "morosidad": 0.0791}]
    credito = json.loads((tmp_path / "credito_composicion.json").read_text(encoding="utf-8"))
    assert [(c["categoria"], c["participacion"]) for c in credito] == [
        ("consumo", 0.75),
        ("microcredito", 0.25),
    ]
    riesgos = json.loads((tmp_path / "riesgos_resumen.json").read_text(encoding="utf-8"))
    assert riesgos["alertas"][0]["entidades_3_o_mas_rojos"] == 1
    assert riesgos["sensibilidad"][0]["aumento_morosidad_pp"] == 5
    assert "ruc" not in json.dumps(riesgos)
    metadatos = json.loads((tmp_path / "metadatos.json").read_text(encoding="utf-8"))
    assert metadatos["ultimo_mes"] == "2026-10-31"
    assert metadatos["actualizado_en"] == "2026-12-22T00:00:00+00:00"
    assert metadatos["filas_estados_financieros"] == 5
    assert metadatos["filas_volumen_credito"] == 3
    assert metadatos["entidades"] == 2
