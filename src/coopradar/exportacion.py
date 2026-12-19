"""Exportación de los marts: Parquet para Power BI y JSON livianos para el portafolio web."""

import json
import logging
from datetime import date, datetime
from decimal import Decimal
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


# Solo agregados por segmento o sistema: el detalle por entidad queda en el dashboard.
CARTERA_14 = "CARTERA DE CREDITOS(cuenta 14, excepto tarjetas de crédito)"
DECIMALES = 6


def _valor(valor: object) -> object:
    if isinstance(valor, (date, datetime)):
        return valor.isoformat()
    if isinstance(valor, (Decimal, float)):
        return round(float(valor), DECIMALES)
    return valor


def _registros(
    con: duckdb.DuckDBPyConnection, consulta: str, parametros: list | None = None
) -> list:
    cursor = con.execute(consulta, parametros or [])
    columnas = [d[0] for d in cursor.description]
    return [
        {c: _valor(v) for c, v in zip(columnas, fila, strict=True)} for fila in cursor.fetchall()
    ]


def _json(contenido: object) -> str:
    """Listas con un registro por línea, para que el historial de Git muestre qué cambió."""
    if isinstance(contenido, list):
        return "[\n" + ",\n".join(json.dumps(r, ensure_ascii=False) for r in contenido) + "\n]"
    if isinstance(contenido, dict) and any(isinstance(v, list) for v in contenido.values()):
        partes = [f"{json.dumps(k, ensure_ascii=False)}: {_json(v)}" for k, v in contenido.items()]
        return "{\n" + ",\n".join(partes) + "\n}"
    return json.dumps(contenido, ensure_ascii=False, indent=2)


def _escribir_json(ruta: Path, contenido: object) -> None:
    ruta.write_text(_json(contenido) + "\n", encoding="utf-8", newline="\n")
    log.info("Exportado %s", ruta.name)


def _indicadores(con: duckdb.DuckDBPyConnection, tabla: str) -> list[str]:
    """Columnas de razones de un agregado (sin numeradores ni denominadores)."""
    columnas = [
        fila[0]
        for fila in con.execute(
            "select column_name from information_schema.columns "
            "where table_schema = ? and table_name = ? order by ordinal_position",
            [ESQUEMA_MARTS, tabla],
        ).fetchall()
    ]
    return [
        c
        for c in columnas
        if not c.endswith(("_numerador", "_denominador"))
        and c not in {"fecha_corte", "segmento", "entidades"}
    ]


def exportar_web(
    con: duckdb.DuckDBPyConnection, dir_web: Path, version: str, generado_en: datetime
) -> list[Path]:
    """Escribe los JSON de exports/web a partir de los marts agregados."""
    dir_web.mkdir(parents=True, exist_ok=True)
    razones_sistema = ", ".join(_indicadores(con, "agg_indicadores_sistema_mes"))
    razones_segmento = ", ".join(_indicadores(con, "agg_indicadores_segmento_mes"))
    contenidos = {
        "indicadores_sistema.json": _registros(
            con,
            f"select fecha_corte, entidades, {razones_sistema} "
            "from marts.agg_indicadores_sistema_mes order by fecha_corte",
        ),
        "indicadores_segmento.json": _registros(
            con,
            f"select fecha_corte, segmento, entidades, {razones_segmento} "
            "from marts.agg_indicadores_segmento_mes order by fecha_corte, segmento",
        ),
        "concentracion.json": _registros(
            con, "select * from marts.fct_concentracion order by fecha_corte, ambito"
        ),
        "credito_composicion.json": _registros(
            con,
            """
            select
                volumen.fecha_corte,
                tipos.categoria,
                sum(volumen.monto_concedido) as monto_concedido,
                sum(volumen.nro_operaciones) as operaciones,
                sum(volumen.monto_concedido)
                / sum(sum(volumen.monto_concedido)) over (partition by volumen.fecha_corte)
                    as participacion
            from marts.fct_volumen_credito as volumen
            inner join marts.dim_tipo_credito as tipos on volumen.tipo_credito = tipos.tipo_credito
            where volumen.tipo_operacion = ?
            group by volumen.fecha_corte, tipos.categoria
            order by volumen.fecha_corte, tipos.categoria
            """,
            [CARTERA_14],
        ),
        "riesgos_resumen.json": {
            "alertas": _registros(
                con,
                """
                select
                    fecha_corte,
                    segmento,
                    count(*) as entidades,
                    count(*) filter (where indicadores_en_rojo >= 3) as entidades_3_o_mas_rojos,
                    avg(puntaje_compuesto) as puntaje_camel_promedio
                from marts.fct_puntaje_camel
                group by fecha_corte, segmento
                order by fecha_corte, segmento
                """,
            ),
            "sensibilidad": _registros(
                con,
                """
                select
                    sensibilidad.fecha_corte, sensibilidad.segmento, sensibilidad.escenario,
                    escenarios.aumento_morosidad_pp, sensibilidad.entidades,
                    sensibilidad.solvencia, sensibilidad.solvencia_estresada,
                    sensibilidad.solvencia_p10_historico,
                    sensibilidad.entidades_patrimonio_negativo,
                    sensibilidad.entidades_bajo_p10_historico
                from marts.fct_sensibilidad_solvencia as sensibilidad
                inner join seeds.escenarios_sensibilidad as escenarios
                    on sensibilidad.escenario = escenarios.escenario
                order by
                    sensibilidad.fecha_corte, sensibilidad.segmento,
                    escenarios.aumento_morosidad_pp
                """,
            ),
        },
    }
    primer_mes, ultimo_mes = con.execute(
        "select min(fecha_corte), max(fecha_corte) from marts.agg_indicadores_sistema_mes"
    ).fetchone()
    # Volumen de datos que cita la web; crece cada mes.
    filas_estados, entidades = con.execute(
        "select (select count(*) from marts.fct_saldos_mensuales), "
        "(select count(*) from marts.dim_entidad)"
    ).fetchone()
    (filas_credito,) = con.execute("select count(*) from raw.volumen_credito").fetchone()
    contenidos["metadatos.json"] = {
        "proyecto": "Coop Radar",
        "fuente": "Superintendencia de Economía Popular y Solidaria (SEPS), portal estadístico",
        "version_pipeline": version,
        "actualizado_en": generado_en.isoformat(timespec="seconds"),
        "primer_mes": primer_mes.isoformat(),
        "ultimo_mes": ultimo_mes.isoformat(),
        "alcance": "Cooperativas de los segmentos 1, 2 y 3 y mutualistas; solo agregados",
        "filas_estados_financieros": filas_estados,
        "filas_volumen_credito": filas_credito,
        "entidades": entidades,
    }
    archivos = []
    for nombre, contenido in contenidos.items():
        ruta = dir_web / nombre
        _escribir_json(ruta, contenido)
        archivos.append(ruta)
    return archivos
