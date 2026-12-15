"""Genera el proyecto PBIP del dashboard: tema, fondos, modelo semántico (TMDL) y reporte (PBIR).

Uso: python dashboard/generar_pbip.py  (con los marts exportados en data/marts/)

Crea la estructura inicial completa. Si después se editan los visuales en Power BI Desktop,
volver a ejecutarlo reemplaza esos cambios: Desktop pasa a ser la fuente de verdad.
"""

import json
import logging
import shutil
import uuid
from pathlib import Path

import pyarrow.parquet as pq
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont

from coopradar import config

DIR_DASHBOARD = Path(__file__).resolve().parent
DIR_MARTS = config.DIR_DATOS / "marts"
DIR_REPORTE = DIR_DASHBOARD / "coopradar.Report"
DIR_MODELO = DIR_DASHBOARD / "coopradar.SemanticModel"
DIR_FONDOS = DIR_DASHBOARD / "fondos"
ESQUEMAS = "https://developer.microsoft.com/json-schemas/fabric"
ANCHO, ALTO = 1280, 720
MARGEN = 24
SEPARACION = 16

# Paleta oscura validada (dataviz, todas las parejas, superficie #15201e): los mismos tonos que los
# análisis, aclarados para el fondo oscuro.
FONDO = "#0e1514"
PANEL = "#15201e"
BORDE_PANEL = "#22302d"
TEXTO = "#e6efed"
TEXTO_SECUNDARIO = "#9fb3ae"
ACENTO = "#1fb58f"
SERIES = ["#1fb58f", "#e8743b", "#4a9af0", "#9c9c9c"]
ESTADO = {"verde": "#0aac23", "amarillo": "#fbb315", "rojo": "#dc3c3d"}
# Los tres tipos con más peso llevan los colores de serie; los menores, grises.
COLORES_CATEGORIA = {
    "consumo": SERIES[0],
    "microcredito": SERIES[1],
    "productivo": SERIES[2],
    "inmobiliario": SERIES[3],
    "educativo": "#6f8f88",
    "vivienda_interes_social_publico": "#c7d6d2",
}


def guid(*partes: str) -> str:
    """Identificador estable para que regenerar no cambie los lineageTag."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "coopradar/" + "/".join(partes)))


def escribir(ruta: Path, contenido: str | dict) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(contenido, dict):
        contenido = json.dumps(contenido, ensure_ascii=False, indent=2) + "\n"
    ruta.write_text(contenido, encoding="utf-8", newline="\n")


# --------------------------------------------------------------------------------------------
# Modelo semántico
# --------------------------------------------------------------------------------------------

TABLAS = [
    "dim_tiempo",
    "dim_entidad",
    "dim_segmento",
    "dim_tipo_credito",
    "dim_geografia",
    "fct_indicadores_mensuales",
    "fct_volumen_credito",
    "fct_concentracion",
    "fct_alertas_riesgo",
    "fct_puntaje_camel",
    "fct_sensibilidad_solvencia",
]

RELACIONES = [
    ("fct_indicadores_mensuales", "fecha_corte", "dim_tiempo", "fecha_corte"),
    ("fct_indicadores_mensuales", "ruc", "dim_entidad", "ruc"),
    ("fct_indicadores_mensuales", "segmento", "dim_segmento", "segmento"),
    ("fct_volumen_credito", "fecha_corte", "dim_tiempo", "fecha_corte"),
    ("fct_volumen_credito", "segmento", "dim_segmento", "segmento"),
    ("fct_volumen_credito", "tipo_credito", "dim_tipo_credito", "tipo_credito"),
    ("fct_volumen_credito", "codigo_canton", "dim_geografia", "codigo_canton"),
    ("fct_concentracion", "fecha_corte", "dim_tiempo", "fecha_corte"),
    ("fct_alertas_riesgo", "fecha_corte", "dim_tiempo", "fecha_corte"),
    ("fct_alertas_riesgo", "ruc", "dim_entidad", "ruc"),
    ("fct_puntaje_camel", "fecha_corte", "dim_tiempo", "fecha_corte"),
    ("fct_puntaje_camel", "ruc", "dim_entidad", "ruc"),
    ("fct_puntaje_camel", "segmento", "dim_segmento", "segmento"),
    ("fct_sensibilidad_solvencia", "fecha_corte", "dim_tiempo", "fecha_corte"),
    ("fct_sensibilidad_solvencia", "segmento", "dim_segmento", "segmento"),
]

INDICADORES = [
    ("morosidad", "Morosidad", "Crédito"),
    ("cobertura", "Cobertura", "Crédito"),
    ("solvencia", "Solvencia", "Solvencia"),
    ("liquidez", "Liquidez", "Liquidez"),
    ("roa", "ROA", "Rentabilidad"),
    ("roe", "ROE", "Rentabilidad"),
    ("eficiencia", "Eficiencia", "Rentabilidad"),
    ("intermediacion", "Intermediación", "Liquidez"),
    ("crecimiento_activo", "Crecimiento del activo", "Crecimiento"),
    ("crecimiento_cartera", "Crecimiento de la cartera", "Crecimiento"),
    ("crecimiento_depositos", "Crecimiento de los depósitos", "Crecimiento"),
    ("mezcla_productivo", "Mezcla productivo", "Mezcla de cartera"),
    ("mezcla_consumo", "Mezcla consumo", "Mezcla de cartera"),
    ("mezcla_inmobiliario", "Mezcla inmobiliario", "Mezcla de cartera"),
    ("mezcla_microcredito", "Mezcla microcrédito", "Mezcla de cartera"),
    (
        "mezcla_vivienda_interes_social_publico",
        "Mezcla vivienda de interés social",
        "Mezcla de cartera",
    ),
    ("mezcla_educativo", "Mezcla educativo", "Mezcla de cartera"),
]
CARTERA_14 = "CARTERA DE CREDITOS(cuenta 14, excepto tarjetas de crédito)"
SENS = "fct_sensibilidad_solvencia"


def ultimo_mes(expresion: str, *filtros: str) -> str:
    """La expresión en el último mes del rango filtrado de dim_tiempo."""
    argumentos = ", ".join([expresion, *filtros, "dim_tiempo[fecha_corte] = fecha"])
    return f"VAR fecha = MAX ( dim_tiempo[fecha_corte] )\nRETURN CALCULATE ( {argumentos} )"


def una_entidad(expresion: str) -> str:
    """La expresión en el último mes con datos de la entidad dentro del rango.

    En blanco salvo con una sola entidad elegida (un promedio de percentiles no dice nada). Una
    entidad que salió del sistema muestra su último mes reportado.
    """
    return (
        "IF ( HASONEVALUE ( dim_entidad[ruc] ),\n"
        "VAR fecha = CALCULATE ( MAX ( fct_alertas_riesgo[fecha_corte] ), "
        "REMOVEFILTERS ( fct_alertas_riesgo[indicador] ) )\n"
        f"RETURN CALCULATE ( {expresion}, dim_tiempo[fecha_corte] = fecha )\n)"
    )


def razon_de_sumas(clave: str) -> str:
    num = f"fct_indicadores_mensuales[{clave}_numerador]"
    den = f"fct_indicadores_mensuales[{clave}_denominador]"
    return f"DIVIDE ( CALCULATE ( SUM ( {num} ), NOT ISBLANK ( {den} ) ), SUM ( {den} ) )"


def medidas() -> list[tuple[str, str, str, str]]:
    """(nombre, DAX, formato, carpeta). Razón de sumas sobre numeradores y denominadores."""
    lista = [
        (n, razon_de_sumas(c), "0.00%", f"Indicadores\\{carpeta}") for c, n, carpeta in INDICADORES
    ]
    lista += [
        (f"{n} (último mes)", ultimo_mes(f"[{n}]"), "0.00%", "Indicadores\\Último mes")
        for _, n, _ in INDICADORES[:8]
    ]
    en_sistema = 'fct_concentracion[ambito] = "SISTEMA"'
    cartera_14 = f'fct_volumen_credito[tipo_operacion] = "{CARTERA_14}"'
    estresado = (
        f"DIVIDE ( SUM ( {SENS}[patrimonio] ) - SUM ( {SENS}[perdida] ), "
        f"SUM ( {SENS}[activo] ) - SUM ( {SENS}[perdida] ) )"
    )
    pares = (
        "VAR grupos = CALCULATETABLE ( VALUES ( dim_segmento[grupo_pares] ), "
        "fct_indicadores_mensuales )\n"
        "RETURN CALCULATE ( [Morosidad], REMOVEFILTERS ( dim_entidad ), "
        "dim_segmento[grupo_pares] IN grupos )"
    )
    lista += [
        ("Entidades", "DISTINCTCOUNT ( fct_indicadores_mensuales[ruc] )", "#,0", "Sistema"),
        ("Entidades (último mes)", ultimo_mes("[Entidades]"), "#,0", "Sistema"),
        ("Último corte", "MAX ( fct_indicadores_mensuales[fecha_corte] )", "mmmm yyyy", "Sistema"),
        ("Morosidad del grupo de pares", pares, "0.00%", "Benchmarking"),
        (
            "Monto concedido",
            f"CALCULATE ( SUM ( fct_volumen_credito[monto_concedido] ), {cartera_14} )",
            "#,0",
            "Crédito",
        ),
        (
            "Operaciones concedidas",
            f"CALCULATE ( SUM ( fct_volumen_credito[nro_operaciones] ), {cartera_14} )",
            "#,0",
            "Crédito",
        ),
        (
            "HHI del activo (último mes)",
            ultimo_mes("SUM ( fct_concentracion[hhi_activo] )", en_sistema),
            "#,0",
            "Concentración",
        ),
        (
            "Participación de las 5 mayores (último mes)",
            ultimo_mes("SUM ( fct_concentracion[participacion_top5_activo] )", en_sistema),
            "0.0%",
            "Concentración",
        ),
        (
            "Entidades con 3 o más rojos (último mes)",
            ultimo_mes(
                "COUNTROWS ( fct_puntaje_camel )", "fct_puntaje_camel[indicadores_en_rojo] >= 3"
            ),
            "#,0",
            "Riesgos",
        ),
        (
            "Puntaje CAMEL promedio (último mes)",
            ultimo_mes("AVERAGE ( fct_puntaje_camel[puntaje_compuesto] )"),
            "0.00",
            "Riesgos",
        ),
        (
            "Entidades con puntaje CAMEL (último mes)",
            ultimo_mes("COUNTROWS ( fct_puntaje_camel )"),
            "#,0",
            "Riesgos",
        ),
    ]
    lista += [
        (
            f"Entidades en {color} (último mes)",
            ultimo_mes(
                "COUNTROWS ( fct_alertas_riesgo )", f'fct_alertas_riesgo[semaforo] = "{color}"'
            ),
            "#,0",
            "Riesgos",
        )
        for color in ESTADO
    ]
    lista += [
        (
            "Solvencia base (sensibilidad, último mes)",
            ultimo_mes(f"DIVIDE ( SUM ( {SENS}[patrimonio] ), SUM ( {SENS}[activo] ) )"),
            "0.00%",
            "Riesgos",
        ),
        ("Solvencia estresada (último mes)", ultimo_mes(estresado), "0.00%", "Riesgos"),
        (
            "Entidades bajo el P10 histórico, escenario severo (último mes)",
            ultimo_mes(
                f"SUM ( {SENS}[entidades_bajo_p10_historico] )", f'{SENS}[escenario] = "severo"'
            ),
            "#,0",
            "Riesgos",
        ),
        (
            "Valor (último mes)",
            una_entidad("AVERAGE ( fct_alertas_riesgo[valor] )"),
            "0.00%",
            "Benchmarking",
        ),
        (
            "Percentil de riesgo (último mes)",
            una_entidad("AVERAGE ( fct_alertas_riesgo[percentil_riesgo] )"),
            "0.00",
            "Benchmarking",
        ),
        (
            "Semáforo (último mes)",
            una_entidad("SELECTEDVALUE ( fct_alertas_riesgo[semaforo] )"),
            "",
            "Benchmarking",
        ),
    ]
    return lista


TIPOS = {
    "string": ("string", "type text"),
    "large_string": ("string", "type text"),
    "date32[day]": ("dateTime", "type date"),
    "int8": ("int64", "Int64.Type"),
    "int16": ("int64", "Int64.Type"),
    "int32": ("int64", "Int64.Type"),
    "int64": ("int64", "Int64.Type"),
    "double": ("double", "type number"),
    "float": ("double", "type number"),
    "bool": ("boolean", "type logical"),
}


def tipo_columna(tipo_arrow: str) -> tuple[str, str]:
    if tipo_arrow.startswith("decimal"):
        return "double", "type number"
    return TIPOS[tipo_arrow]


def columnas(tabla: str) -> list[tuple[str, str]]:
    esquema = pq.read_schema(DIR_MARTS / f"{tabla}.parquet")
    return [(campo.name, str(campo.type)) for campo in esquema]


def nombre_tmdl(nombre: str) -> str:
    """Los nombres con espacios o signos van entre comillas simples en TMDL."""
    if nombre.replace("_", "").isalnum() and nombre.isascii():
        return nombre
    return "'" + nombre.replace("'", "''") + "'"


def dax_tmdl(dax: str, sangria: str) -> str:
    """Una expresión de una línea va en la misma línea; varias líneas van en bloque sangrado."""
    if "\n" not in dax:
        return " " + dax
    return "\n" + "\n".join(sangria + linea for linea in dax.split("\n"))


def tabla_tmdl(tabla: str) -> str:
    claves_ocultas = {
        f"{c}_{parte}" for c, _, _ in INDICADORES for parte in ("numerador", "denominador")
    }
    lineas = [f"table {tabla}", f"\tlineageTag: {guid(tabla)}"]
    if tabla == "dim_tiempo":
        lineas.append("\tdataCategory: Time")
    lineas.append("")
    tipos_m = []
    for nombre, tipo_arrow in columnas(tabla):
        tipo_tmdl, tipo_m = tipo_columna(tipo_arrow)
        tipos_m.append(f'{{"{nombre}", {tipo_m}}}')
        lineas += [f"\tcolumn {nombre_tmdl(nombre)}", f"\t\tdataType: {tipo_tmdl}"]
        if tipo_tmdl == "dateTime":
            lineas.append("\t\tformatString: dd/mm/yyyy")
        if tabla == "dim_tiempo" and nombre == "fecha_corte":
            lineas.append("\t\tisKey")
        if nombre in claves_ocultas:
            lineas.append("\t\tisHidden")
        if tabla == "dim_tiempo" and nombre == "nombre_mes":
            lineas.append("\t\tsortByColumn: mes")
        if tabla == "dim_segmento" and nombre == "segmento":
            lineas.append("\t\tsortByColumn: orden")
        lineas += [
            f"\t\tlineageTag: {guid(tabla, nombre)}",
            "\t\tsummarizeBy: none",
            f"\t\tsourceColumn: {nombre}",
            "",
        ]
        if tipo_tmdl == "dateTime":
            lineas += ["\t\tannotation UnderlyingDateTimeDataType = Date", ""]
    if tabla == "fct_puntaje_camel":
        lineas += [
            "\tcolumn puntaje_redondeado = ROUND ( fct_puntaje_camel[puntaje_compuesto], 0 )",
            "\t\tdataType: double",
            f"\t\tlineageTag: {guid(tabla, 'puntaje_redondeado')}",
            "\t\tsummarizeBy: none",
            "",
        ]
    lineas += [
        f"\tpartition {tabla} = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\t\tlet",
        f'\t\t\t\t    Origen = Parquet.Document(File.Contents(RutaMarts & "{tabla}.parquet")),',
        f"\t\t\t\t    Tipos = Table.TransformColumnTypes(Origen, {{{', '.join(tipos_m)}}})",
        "\t\t\t\tin",
        "\t\t\t\t    Tipos",
        "",
    ]
    return "\n".join(lineas)


def medidas_tmdl() -> str:
    lineas = ["table _Medidas", f"\tlineageTag: {guid('_Medidas')}", ""]
    for nombre, dax, formato, carpeta in medidas():
        lineas.append(f"\tmeasure {nombre_tmdl(nombre)} ={dax_tmdl(dax, chr(9) * 3)}")
        if formato:
            lineas.append(f"\t\tformatString: {formato}")
        lineas += [
            f"\t\tdisplayFolder: {carpeta}",
            f"\t\tlineageTag: {guid('_Medidas', nombre)}",
            "",
        ]
    lineas += [
        "\tcolumn Columna",
        "\t\tdataType: string",
        "\t\tisHidden",
        f"\t\tlineageTag: {guid('_Medidas', 'Columna')}",
        "\t\tsummarizeBy: none",
        "\t\tisNameInferred",
        "\t\tsourceColumn: [Columna]",
        "",
        "\tpartition _Medidas = calculated",
        "\t\tmode: import",
        '\t\tsource = ROW ( "Columna", BLANK () )',
        "",
    ]
    return "\n".join(lineas)


def generar_modelo() -> None:
    if DIR_MODELO.exists():
        shutil.rmtree(DIR_MODELO)
    escribir(
        DIR_MODELO / "definition.pbism",
        {
            "$schema": f"{ESQUEMAS}/item/semanticModel/definitionProperties/1.0.0/schema.json",
            "version": "4.2",
            "settings": {},
        },
    )
    definicion = DIR_MODELO / "definition"
    escribir(definicion / "database.tmdl", "database\n\tcompatibilityLevel: 1601\n")
    orden = ["RutaMarts", *TABLAS]
    escribir(
        definicion / "model.tmdl",
        "\n".join(
            [
                "model Model",
                "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
                "\tdataAccessOptions",
                "\t\tlegacyRedirects",
                "\t\treturnErrorValuesAsNull",
                "",
                f"annotation PBI_QueryOrder = {json.dumps(orden, ensure_ascii=False)}",
                "",
                "annotation __PBI_TimeIntelligenceEnabled = 0",
                "",
                *[f"ref table {t}" for t in [*TABLAS, "_Medidas"]],
                "",
            ]
        ),
    )
    ruta_marts = str(DIR_MARTS) + ("\\" if "\\" in str(DIR_MARTS) else "/")
    escribir(
        definicion / "expressions.tmdl",
        "\n".join(
            [
                f'expression RutaMarts = "{ruta_marts}" meta '
                '[IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]',
                f"\tlineageTag: {guid('RutaMarts')}",
                "",
                "\tannotation PBI_ResultType = Text",
                "",
            ]
        ),
    )
    for tabla in TABLAS:
        escribir(definicion / "tables" / f"{tabla}.tmdl", tabla_tmdl(tabla))
    escribir(definicion / "tables" / "_Medidas.tmdl", medidas_tmdl())
    relaciones = []
    for desde, col_desde, hacia, col_hacia in RELACIONES:
        relaciones += [
            f"relationship {guid('rel', desde, col_desde, hacia)}",
            f"\tfromColumn: {desde}.{col_desde}",
            f"\ttoColumn: {hacia}.{col_hacia}",
            "",
        ]
    escribir(definicion / "relationships.tmdl", "\n".join(relaciones))


# --------------------------------------------------------------------------------------------
# Tema y fondos
# --------------------------------------------------------------------------------------------


def tema() -> dict:
    color = lambda valor: {"solid": {"color": valor}}  # noqa: E731
    return {
        "name": "Coop Radar",
        "dataColors": SERIES + ["#6f8f88", "#c7d6d2"],
        "background": FONDO,
        "foreground": TEXTO,
        "tableAccent": ACENTO,
        "good": ESTADO["verde"],
        "neutral": ESTADO["amarillo"],
        "bad": ESTADO["rojo"],
        "maximum": ACENTO,
        "center": "#3a4a47",
        "minimum": "#e8743b",
        "textClasses": {
            "callout": {"fontSize": 26, "fontFace": "Segoe UI Semibold", "color": TEXTO},
            "title": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": TEXTO},
            "header": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": TEXTO},
            "label": {"fontSize": 10, "fontFace": "Segoe UI", "color": TEXTO_SECUNDARIO},
        },
        "visualStyles": {
            "*": {
                "*": {
                    "background": [{"show": False}],
                    "border": [{"show": False}],
                    "dropShadow": [{"show": False}],
                    "title": [{"fontColor": color(TEXTO), "fontSize": 12}],
                    "visualHeader": [
                        {"foreground": color(TEXTO_SECUNDARIO), "background": color(PANEL)}
                    ],
                    "categoryAxis": [
                        {"labelColor": color(TEXTO_SECUNDARIO), "gridlineShow": False}
                    ],
                    "valueAxis": [
                        {"labelColor": color(TEXTO_SECUNDARIO), "gridlineColor": color(BORDE_PANEL)}
                    ],
                    "legend": [{"labelColor": color(TEXTO_SECUNDARIO)}],
                }
            },
            "page": {
                "*": {
                    "background": [{"color": color(FONDO), "transparency": 0}],
                    "outspace": [{"color": color("#090e0d")}],
                }
            },
            "card": {
                "*": {
                    "labels": [{"color": color(TEXTO), "fontSize": 24}],
                    "categoryLabels": [{"color": color(TEXTO_SECUNDARIO), "fontSize": 10}],
                }
            },
            "slicer": {"*": {"items": [{"fontColor": color(TEXTO), "background": color(PANEL)}]}},
            "tableEx": {"*": {"grid": [{"gridHorizontalColor": color(BORDE_PANEL)}]}},
        },
    }


def fuente(tamano: int, negrita: bool = False) -> ImageFont.FreeTypeFont:
    familia = ["Segoe UI Semibold" if negrita else "Segoe UI", "DejaVu Sans"]
    ruta = font_manager.findfont(
        font_manager.FontProperties(family=familia), fallback_to_default=True
    )
    return ImageFont.truetype(ruta, tamano)


def fondo(
    titulo: str,
    subtitulo: str,
    paneles: list[tuple[int, int, int, int]],
    ancho: int = ANCHO,
    alto: int = ALTO,
) -> Image.Image:
    """Fondo de página: barra de título y paneles redondeados donde van los visuales."""
    imagen = Image.new("RGB", (ancho, alto), FONDO)
    dibujo = ImageDraw.Draw(imagen)
    if titulo:
        dibujo.rectangle([0, 0, 6, 72], fill=ACENTO)
        dibujo.text((MARGEN, 14), titulo, font=fuente(22, True), fill=TEXTO)
        dibujo.text((MARGEN, 46), subtitulo, font=fuente(12), fill=TEXTO_SECUNDARIO)
        dibujo.text(
            (ancho - MARGEN, alto - 14),
            "Coop Radar · datos SEPS",
            font=fuente(9),
            fill=TEXTO_SECUNDARIO,
            anchor="rs",
        )
    for x, y, w, h in paneles:
        dibujo.rounded_rectangle([x, y, x + w, y + h], radius=8, fill=PANEL, outline=BORDE_PANEL)
    return imagen


# --------------------------------------------------------------------------------------------
# Reporte
# --------------------------------------------------------------------------------------------


def columna(tabla: str, nombre: str, visible: str | None = None) -> dict:
    proyeccion = {
        "field": {"Column": {"Expression": {"SourceRef": {"Entity": tabla}}, "Property": nombre}},
        "queryRef": f"{tabla}.{nombre}",
        "nativeQueryRef": nombre,
    }
    if visible:
        proyeccion["displayName"] = visible
    return proyeccion


def medida(nombre: str, visible: str | None = None) -> dict:
    proyeccion = {
        "field": {
            "Measure": {"Expression": {"SourceRef": {"Entity": "_Medidas"}}, "Property": nombre}
        },
        "queryRef": f"_Medidas.{nombre}",
        "nativeQueryRef": nombre,
    }
    if visible:
        proyeccion["displayName"] = visible
    return proyeccion


def colores_por_valor(campo: dict, colores: dict[str, str]) -> dict:
    """Color fijo para cada valor de una serie (más categorías que colores en el tema)."""
    return {
        "dataPoint": [
            {
                "properties": {"fill": {"solid": {"color": texto(color)}}},
                "selector": {
                    "data": [
                        {
                            "scopeId": {
                                "Comparison": {
                                    "ComparisonKind": 0,
                                    "Left": campo["field"],
                                    "Right": {"Literal": {"Value": f"'{valor}'"}},
                                }
                            }
                        }
                    ]
                },
            }
            for valor, color in colores.items()
        ]
    }


def literal(valor: str) -> dict:
    return {"expr": {"Literal": {"Value": valor}}}


def texto(valor: str) -> dict:
    return literal("'" + valor.replace("'", "''") + "'")


def visual(
    nombre: str,
    tipo: str,
    posicion: tuple[int, int, int, int],
    roles: dict[str, list[dict]],
    titulo: str | None = None,
    objetos: dict | None = None,
    orden: int = 0,
    descendente_por: dict | None = None,
    tooltip_pagina: bool = False,
) -> dict:
    x, y, w, h = posicion
    contenedor = {"title": [{"properties": {"show": literal("false")}}]}
    if titulo:
        contenedor = {"title": [{"properties": {"show": literal("true"), "text": texto(titulo)}}]}
    if tooltip_pagina:
        contenedor["visualTooltip"] = [
            {"properties": {"type": texto("Canvas"), "section": texto("tooltip")}}
        ]
    consulta = {"queryState": {rol: {"projections": campos} for rol, campos in roles.items()}}
    if descendente_por:
        consulta["sortDefinition"] = {
            "sort": [{"field": descendente_por["field"], "direction": "Descending"}],
            "isDefaultSort": True,
        }
    configuracion = {
        "visualType": tipo,
        "query": consulta,
        "visualContainerObjects": contenedor,
        "drillFilterOtherVisuals": True,
    }
    if objetos:
        configuracion["objects"] = objetos
    return {
        "$schema": f"{ESQUEMAS}/item/report/definition/visualContainer/2.0.0/schema.json",
        "name": nombre,
        "position": {"x": x, "y": y, "z": orden, "width": w, "height": h, "tabOrder": orden},
        "visual": configuracion,
    }


def slicer_fechas(nombre: str, posicion: tuple[int, int, int, int]) -> dict:
    return visual(
        nombre,
        "slicer",
        posicion,
        {"Values": [columna("dim_tiempo", "fecha_corte", "Periodo")]},
        objetos={"data": [{"properties": {"mode": texto("Between")}}]},
    )


def slicer_lista(
    nombre: str,
    posicion: tuple[int, int, int, int],
    tabla: str,
    campo: str,
    visible: str,
    unico: bool = False,
) -> dict:
    objetos = {"data": [{"properties": {"mode": texto("Dropdown")}}]}
    if unico:
        objetos["selection"] = [{"properties": {"singleSelect": literal("true")}}]
    return visual(
        nombre, "slicer", posicion, {"Values": [columna(tabla, campo, visible)]}, objetos=objetos
    )


def tarjeta(nombre: str, posicion: tuple[int, int, int, int], nombre_medida: str) -> dict:
    return visual(nombre, "card", posicion, {"Values": [medida(nombre_medida)]})


def linea(
    nombre: str,
    posicion: tuple[int, int, int, int],
    nombre_medida: str,
    titulo: str,
    serie: tuple[str, str] | None = None,
) -> dict:
    roles = {"Category": [columna("dim_tiempo", "fecha_corte")], "Y": [medida(nombre_medida)]}
    if serie:
        roles["Series"] = [columna(*serie)]
    return visual(nombre, "lineChart", posicion, roles, titulo=titulo, tooltip_pagina=True)


def rejilla(
    columnas_: int, filas: int, y0: int, alto_total: int
) -> list[tuple[int, int, int, int]]:
    """Celdas de una cuadrícula con márgenes y separación uniformes."""
    ancho = (ANCHO - 2 * MARGEN - (columnas_ - 1) * SEPARACION) // columnas_
    alto = (alto_total - (filas - 1) * SEPARACION) // filas
    return [
        (MARGEN + c * (ancho + SEPARACION), y0 + f * (alto + SEPARACION), ancho, alto)
        for f in range(filas)
        for c in range(columnas_)
    ]


Y_CONTENIDO = 96
ALTO_CONTENIDO = ALTO - Y_CONTENIDO - 32
POS_FECHAS = (ANCHO - MARGEN - 340, 18, 340, 56)


def paginas() -> list[dict]:
    """Páginas con sus visuales y los paneles del fondo (mismas posiciones)."""
    resultado = []

    tarjetas = rejilla(5, 1, Y_CONTENIDO, 104)
    graficos = rejilla(2, 2, Y_CONTENIDO + 104 + SEPARACION, ALTO_CONTENIDO - 104 - SEPARACION)
    nombres_tarjeta = [
        "Morosidad (último mes)",
        "Solvencia (último mes)",
        "Liquidez (último mes)",
        "ROA (último mes)",
        "Entidades (último mes)",
    ]
    lineas_resumen = [
        ("Morosidad", "Morosidad del sistema"),
        ("Liquidez", "Liquidez del sistema"),
        ("Solvencia", "Solvencia aproximada del sistema"),
        ("ROA", "ROA del sistema"),
    ]
    resultado.append(
        {
            "nombre": "resumen",
            "titulo": "Resumen del sistema",
            "subtitulo": (
                "Indicadores del sistema cooperativo (segmentos 1, 2, 3 y mutualistas). "
                "Tarjetas: último mes del rango."
            ),
            "visuales": [slicer_fechas("resumen_fechas", POS_FECHAS)]
            + [
                tarjeta(f"resumen_tarjeta_{i}", p, m)
                for i, (p, m) in enumerate(zip(tarjetas, nombres_tarjeta, strict=True))
            ]
            + [
                linea(f"resumen_linea_{i}", p, m, t)
                for i, (p, (m, t)) in enumerate(zip(graficos, lineas_resumen, strict=True))
            ],
            "paneles": tarjetas + graficos,
        }
    )

    celdas = rejilla(2, 2, Y_CONTENIDO, ALTO_CONTENIDO)
    por_segmento = [
        ("Morosidad", "Morosidad por segmento"),
        ("Solvencia", "Solvencia aproximada por segmento"),
        ("Liquidez", "Liquidez por segmento"),
        ("ROA", "ROA por segmento"),
    ]
    resultado.append(
        {
            "nombre": "segmentos",
            "titulo": "Segmentos",
            "subtitulo": "Razón de sumas por segmento. Las mutualistas se muestran aparte.",
            "visuales": [slicer_fechas("segmentos_fechas", POS_FECHAS)]
            + [
                linea(f"segmentos_linea_{i}", p, m, t, ("dim_segmento", "segmento", "Segmento"))
                for i, (p, (m, t)) in enumerate(zip(celdas, por_segmento, strict=True))
            ],
            "paneles": celdas,
        }
    )

    ancho_izq = 800
    composicion = (MARGEN, Y_CONTENIDO, ancho_izq, 300)
    x_der = MARGEN + ancho_izq + SEPARACION
    ancho_der = ANCHO - MARGEN - x_der
    tarjeta_monto = (x_der, Y_CONTENIDO, ancho_der, 142)
    tarjeta_ops = (x_der, Y_CONTENIDO + 142 + SEPARACION, ancho_der, 142)
    abajo = rejilla(2, 1, Y_CONTENIDO + 300 + SEPARACION, ALTO_CONTENIDO - 300 - SEPARACION)
    categoria = columna("dim_tipo_credito", "categoria", "Tipo de crédito")
    resultado.append(
        {
            "nombre": "credito",
            "titulo": "Crédito",
            "subtitulo": (
                "Crédito nuevo (cartera 14) por tipo y provincia, "
                "y mezcla de la cartera de las entidades."
            ),
            "visuales": [
                slicer_fechas("credito_fechas", POS_FECHAS),
                slicer_lista(
                    "credito_segmento",
                    (POS_FECHAS[0] - 216, 18, 200, 56),
                    "dim_segmento",
                    "segmento",
                    "Segmento",
                ),
                visual(
                    "credito_composicion",
                    "hundredPercentStackedColumnChart",
                    composicion,
                    {
                        "Category": [columna("dim_tiempo", "anio")],
                        "Y": [medida("Monto concedido")],
                        "Series": [categoria],
                    },
                    titulo="Composición del crédito concedido por año",
                    objetos=colores_por_valor(categoria, COLORES_CATEGORIA),
                ),
                tarjeta("credito_monto", tarjeta_monto, "Monto concedido"),
                tarjeta("credito_operaciones", tarjeta_ops, "Operaciones concedidas"),
                visual(
                    "credito_provincias",
                    "clusteredBarChart",
                    abajo[0],
                    {
                        "Category": [columna("dim_geografia", "provincia")],
                        "Y": [medida("Monto concedido")],
                    },
                    titulo="Monto concedido por provincia",
                    descendente_por=medida("Monto concedido"),
                ),
                linea(
                    "credito_microcredito",
                    abajo[1],
                    "Mezcla microcrédito",
                    "Peso del microcrédito en la cartera por segmento",
                    ("dim_segmento", "segmento", "Segmento"),
                ),
            ],
            "paneles": [composicion, tarjeta_monto, tarjeta_ops, *abajo],
        }
    )

    tarjetas_r = rejilla(3, 1, Y_CONTENIDO, 104)
    y_r = Y_CONTENIDO + 104 + SEPARACION
    alto_r = ALTO_CONTENIDO - 104 - SEPARACION
    matriz = (MARGEN, y_r, 600, alto_r)
    x_r = MARGEN + 600 + SEPARACION
    ancho_r = ANCHO - MARGEN - x_r
    alto_mitad = (alto_r - SEPARACION) // 2
    sens = (x_r, y_r, ancho_r, alto_mitad)
    camel = (x_r, y_r + alto_mitad + SEPARACION, ancho_r, alto_mitad)
    resultado.append(
        {
            "nombre": "riesgos",
            "titulo": "Riesgos",
            "subtitulo": (
                "Alertas frente a los pares, puntaje analítico tipo CAMEL "
                "(no es una calificación oficial) y sensibilidad."
            ),
            "visuales": [
                slicer_fechas("riesgos_fechas", POS_FECHAS),
                tarjeta("riesgos_rojos", tarjetas_r[0], "Entidades con 3 o más rojos (último mes)"),
                tarjeta("riesgos_camel", tarjetas_r[1], "Puntaje CAMEL promedio (último mes)"),
                tarjeta(
                    "riesgos_p10",
                    tarjetas_r[2],
                    "Entidades bajo el P10 histórico, escenario severo (último mes)",
                ),
                visual(
                    "riesgos_semaforo",
                    "pivotTable",
                    matriz,
                    {
                        "Rows": [columna("fct_alertas_riesgo", "indicador", "Indicador")],
                        "Values": [
                            medida(f"Entidades en {color} (último mes)", color.capitalize())
                            for color in ESTADO
                        ],
                    },
                    titulo="Entidades por indicador y semáforo (último mes)",
                    objetos={
                        "subTotals": [
                            {
                                "properties": {
                                    "rowSubtotals": literal("false"),
                                    "columnSubtotals": literal("false"),
                                }
                            }
                        ]
                    },
                ),
                visual(
                    "riesgos_sensibilidad",
                    "clusteredBarChart",
                    sens,
                    {
                        "Category": [columna("dim_segmento", "segmento", "Segmento")],
                        "Y": [medida("Solvencia estresada (último mes)")],
                        "Series": [columna(SENS, "escenario", "Escenario")],
                    },
                    titulo="Solvencia estresada por segmento y escenario (último mes)",
                ),
                visual(
                    "riesgos_camel_distribucion",
                    "clusteredColumnChart",
                    camel,
                    {
                        "Category": [columna("fct_puntaje_camel", "puntaje_redondeado", "Puntaje")],
                        "Y": [medida("Entidades con puntaje CAMEL (último mes)", "Entidades")],
                    },
                    titulo="Distribución del puntaje CAMEL, último mes (1 mejor, 5 peor)",
                ),
            ],
            "paneles": [*tarjetas_r, matriz, sens, camel],
        }
    )

    alto_selector = 72
    selector = (MARGEN, Y_CONTENIDO, 600, alto_selector)
    percentiles = (
        MARGEN,
        Y_CONTENIDO + alto_selector + SEPARACION,
        600,
        ALTO_CONTENIDO - alto_selector - SEPARACION,
    )
    x_b = MARGEN + 600 + SEPARACION
    ancho_b = ANCHO - MARGEN - x_b
    alto_b = (ALTO_CONTENIDO - SEPARACION) // 2
    tabla_b = (x_b, Y_CONTENIDO, ancho_b, alto_b)
    linea_b = (x_b, Y_CONTENIDO + alto_b + SEPARACION, ancho_b, alto_b)
    resultado.append(
        {
            "nombre": "benchmarking",
            "titulo": "Benchmarking de entidad",
            "subtitulo": (
                "Elige una cooperativa: percentil de riesgo de cada indicador frente a su "
                "grupo de pares, en su último mes reportado dentro del rango."
            ),
            "visuales": [
                slicer_fechas("benchmarking_fechas", POS_FECHAS),
                slicer_lista(
                    "benchmarking_entidad",
                    selector,
                    "dim_entidad",
                    "razon_social",
                    "Cooperativa",
                    unico=True,
                ),
                visual(
                    "benchmarking_percentiles",
                    "clusteredBarChart",
                    percentiles,
                    {
                        "Category": [columna("fct_alertas_riesgo", "indicador", "Indicador")],
                        "Y": [medida("Percentil de riesgo (último mes)", "Percentil de riesgo")],
                    },
                    titulo="Percentil de riesgo frente a los pares (1 = el más riesgoso)",
                    descendente_por=medida("Percentil de riesgo (último mes)"),
                ),
                visual(
                    "benchmarking_tabla",
                    "tableEx",
                    tabla_b,
                    {
                        "Values": [
                            columna("fct_alertas_riesgo", "indicador", "Indicador"),
                            medida("Valor (último mes)", "Valor"),
                            medida("Percentil de riesgo (último mes)", "Percentil de riesgo"),
                            medida("Semáforo (último mes)", "Semáforo"),
                        ],
                    },
                    titulo="Indicadores del último mes reportado",
                    objetos={"total": [{"properties": {"totals": literal("false")}}]},
                ),
                visual(
                    "benchmarking_morosidad",
                    "lineChart",
                    linea_b,
                    {
                        "Category": [columna("dim_tiempo", "fecha_corte")],
                        "Y": [
                            medida("Morosidad", "Entidad"),
                            medida("Morosidad del grupo de pares", "Grupo de pares"),
                        ],
                    },
                    titulo="Morosidad de la entidad y de su grupo de pares",
                ),
            ],
            "paneles": [selector, percentiles, tabla_b, linea_b],
        }
    )

    pequenas = [(8 + c * 156, 8 + f * 116, 148, 108) for f in range(2) for c in range(2)]
    resultado.append(
        {
            "nombre": "tooltip",
            "titulo": "",
            "subtitulo": "",
            "tooltip": True,
            "visuales": [
                tarjeta(f"tooltip_{i}", p, m)
                for i, (p, m) in enumerate(
                    zip(pequenas, ["Morosidad", "Solvencia", "Liquidez", "ROA"], strict=True)
                )
            ],
            "paneles": pequenas,
            "ancho": 320,
            "alto": 240,
        }
    )
    return resultado


def fondo_pagina(nombre_imagen: str) -> dict:
    return {
        "background": [
            {
                "properties": {
                    "image": {
                        "image": {
                            "name": texto(nombre_imagen),
                            "url": {
                                "expr": {
                                    "ResourcePackageItem": {
                                        "PackageName": "RegisteredResources",
                                        "PackageType": 1,
                                        "ItemName": nombre_imagen,
                                    }
                                }
                            },
                            "scaling": texto("Fit"),
                        }
                    },
                    "transparency": literal("0D"),
                }
            }
        ]
    }


def generar_reporte() -> None:
    if DIR_REPORTE.exists():
        shutil.rmtree(DIR_REPORTE)
    recursos = DIR_REPORTE / "StaticResources" / "RegisteredResources"
    escribir(DIR_DASHBOARD / "tema_coopradar.json", tema())
    escribir(recursos / "tema_coopradar.json", tema())
    escribir(
        DIR_REPORTE / "definition.pbir",
        {
            "$schema": f"{ESQUEMAS}/item/report/definitionProperties/2.0.0/schema.json",
            "version": "4.0",
            "datasetReference": {"byPath": {"path": "../coopradar.SemanticModel"}},
        },
    )
    definicion = DIR_REPORTE / "definition"
    escribir(
        definicion / "version.json",
        {
            "$schema": f"{ESQUEMAS}/item/report/definition/versionMetadata/1.0.0/schema.json",
            "version": "2.0.0",
        },
    )
    lista = paginas()
    items = [{"name": "tema_coopradar.json", "path": "tema_coopradar.json", "type": "CustomTheme"}]
    DIR_FONDOS.mkdir(parents=True, exist_ok=True)
    for pagina in lista:
        ancho, alto = pagina.get("ancho", ANCHO), pagina.get("alto", ALTO)
        imagen = f"fondo_{pagina['nombre']}.png"
        lienzo = fondo(pagina["titulo"], pagina["subtitulo"], pagina["paneles"], ancho, alto)
        lienzo.save(DIR_FONDOS / imagen)
        recursos.mkdir(parents=True, exist_ok=True)
        lienzo.save(recursos / imagen)
        items.append({"name": imagen, "path": imagen, "type": "Image"})
        datos_pagina = {
            "$schema": f"{ESQUEMAS}/item/report/definition/page/2.0.0/schema.json",
            "name": pagina["nombre"],
            "displayName": pagina["titulo"] or "Tooltip",
            "displayOption": "FitToPage",
            "height": alto,
            "width": ancho,
            "objects": fondo_pagina(imagen),
        }
        if pagina.get("tooltip"):
            datos_pagina["type"] = "Tooltip"
            datos_pagina["visibility"] = "HiddenInViewMode"
            datos_pagina["pageBinding"] = {"name": guid("tooltip"), "type": "Tooltip"}
        carpeta = definicion / "pages" / pagina["nombre"]
        escribir(carpeta / "page.json", datos_pagina)
        for orden, contenido in enumerate(pagina["visuales"]):
            contenido["position"]["z"] = orden
            contenido["position"]["tabOrder"] = orden
            escribir(carpeta / "visuals" / contenido["name"] / "visual.json", contenido)
    escribir(
        definicion / "pages" / "pages.json",
        {
            "$schema": f"{ESQUEMAS}/item/report/definition/pagesMetadata/1.0.0/schema.json",
            "pageOrder": [p["nombre"] for p in lista],
            "activePageName": lista[0]["nombre"],
        },
    )
    escribir(
        definicion / "report.json",
        {
            "$schema": f"{ESQUEMAS}/item/report/definition/report/3.0.0/schema.json",
            "themeCollection": {
                "customTheme": {
                    "name": "tema_coopradar.json",
                    "reportVersionAtImport": {
                        "visual": "2.0.0",
                        "report": "3.0.0",
                        "page": "2.0.0",
                    },
                    "type": "RegisteredResources",
                }
            },
            "resourcePackages": [
                {"name": "RegisteredResources", "type": "RegisteredResources", "items": items}
            ],
        },
    )
    escribir(
        DIR_DASHBOARD / "coopradar.pbip",
        {
            "$schema": f"{ESQUEMAS}/pbip/pbipProperties/1.0.0/schema.json",
            "version": "1.0",
            "artifacts": [{"report": {"path": "coopradar.Report"}}],
            "settings": {"enableAutoRecovery": True},
        },
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    generar_modelo()
    generar_reporte()
    logging.info("Proyecto generado en %s", DIR_DASHBOARD)
