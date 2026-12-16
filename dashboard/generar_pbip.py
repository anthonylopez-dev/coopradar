"""Genera el proyecto PBIP del dashboard: tema, fondos, modelo semántico (TMDL) y reporte (PBIR).

Uso: python dashboard/generar_pbip.py  (con los marts exportados en data/marts/)

Crea la estructura completa. Si después se editan los visuales en Power BI Desktop, volver a
ejecutarlo reemplaza esos cambios: Desktop pasa a ser la fuente de verdad.

Los títulos de página, los filtros y los títulos de cada panel se dibujan en la imagen de fondo,
con márgenes fijos; los visuales van encima, sin título propio. Las tarjetas y los gráficos que
Power BI no trae (pendientes, sensibilidad, posición frente a los pares, ficha de la entidad y el
tooltip) son medidas que devuelven un SVG y se muestran como imagen en una tabla.
"""

import itertools
import json
import logging
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path

import pyarrow.parquet as pq
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont

from coopradar import config

DIR_DASHBOARD = Path(__file__).resolve().parent
DIR_MARTS = config.DIR_DATOS / "marts"
# Origen por defecto de los datos: los Parquet que el pipeline mensual publica en el release. La
# descarga se carga entera en memoria (Binary.Buffer) porque Parquet.Document no lee un flujo.
# Cualquiera que abra el proyecto solo tiene que actualizar; para usar los marts locales se cambia
# el parámetro RutaMarts a la carpeta data\marts\ (terminada en barra invertida).
URL_DATOS = "https://github.com/anthonylopez-dev/coopradar/releases/download/datos-latest/"
DIR_REPORTE = DIR_DASHBOARD / "coopradar.Report"
DIR_MODELO = DIR_DASHBOARD / "coopradar.SemanticModel"
DIR_FONDOS = DIR_DASHBOARD / "fondos"
ESQUEMAS = "https://developer.microsoft.com/json-schemas/fabric"
ANCHO, ALTO = 1280, 720
MARGEN = 24
SEPARACION = 16
Y_CONTENIDO = 86
Y_FIN = ALTO - 24

# Paleta (dataviz): fondo de tinta neutra; un color fijo por segmento en todo el proyecto (verde
# agua, azul y naranja pasan juntos las pruebas de daltonismo y contraste sobre el panel, en todas
# las parejas); el sistema en el color del texto; los tipos de crédito en otra familia (magenta y
# amarillo) para que ningún color signifique dos cosas; las mutualistas y "otros" en gris, siempre
# con su nombre.
FONDO = "#0e1217"
PANEL = "#161b22"
BORDE_PANEL = "#262d36"
BANDA = "#1d242d"
TEXTO = "#e9edf2"
TEXTO_SECUNDARIO = "#9aa4b1"
TEXTO_TENUE = "#5d6773"
ACENTO = "#00a888"
GRIS = "#7d8794"
NEUTRO_BARRA = "#c3cad3"
SEGMENTOS = {
    "SEGMENTO 1": ("Segmento 1", "#00a888"),
    "SEGMENTO 2": ("Segmento 2", "#338ced"),
    "SEGMENTO 3": ("Segmento 3", "#e76624"),
    "SEGMENTO 1 MUTUALISTA": ("Mutualistas", GRIS),
}
GRUPOS_CREDITO = {"Consumo": "#e24d8b", "Microcrédito": "#d28e05", "Otros": GRIS}
ESTADO = {"verde": "#0aac23", "amarillo": "#fbb315", "rojo": "#dc3c3d"}
MEJORA, EMPEORA = "#53c556", "#eb6263"
# Escala de un solo tono (tinta), para magnitudes: no compite con ningún color de serie.
RAMPA = ("#1d242d", "#f4f6f8")
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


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
# Indicadores que se dibujan con una línea por segmento.
POR_SEGMENTO = ["Morosidad", "Cobertura", "Solvencia", "Liquidez", "ROA", "Eficiencia"]
POR_SEGMENTO_EXTRA = ["Mezcla microcrédito", "Entidades con 3 o más rojos"]
NOMBRE_ALERTA = {
    "cobertura": "Cobertura",
    "eficiencia": "Eficiencia",
    "intermediacion": "Intermediación",
    "liquidez": "Liquidez",
    "mezcla_consumo": "Peso del consumo",
    "mezcla_microcredito": "Peso del microcrédito",
    "morosidad": "Morosidad",
    "roa": "ROA",
    "roe": "ROE",
    "solvencia": "Solvencia",
}
# Indicadores de la matriz de deterioro (porcentaje de entidades que empeoraron en 12 meses).
DETERIORO = [
    ("morosidad", "Morosidad"),
    ("cobertura", "Cobertura"),
    ("solvencia", "Solvencia"),
    ("liquidez", "Liquidez"),
    ("roa", "ROA"),
    ("eficiencia", "Eficiencia"),
]
CARTERA_14 = "CARTERA DE CREDITOS(cuenta 14, excepto tarjetas de crédito)"
SENS = "fct_sensibilidad_solvencia"


def por_segmento(indicador: str, segmento: str) -> str:
    """Nombre de la medida de un indicador en un segmento (o en el sistema)."""
    etiqueta = SEGMENTOS[segmento][0] if segmento in SEGMENTOS else segmento
    return f"{indicador} · {etiqueta}"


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


def de_los_pares(medida_base: str, tabla_hechos: str) -> str:
    """La medida en todo el grupo de pares de la entidad elegida."""
    return (
        "VAR grupos = CALCULATETABLE ( VALUES ( dim_segmento[grupo_pares] ), "
        f"{tabla_hechos} )\n"
        f"RETURN CALCULATE ( [{medida_base}], REMOVEFILTERS ( dim_entidad ), "
        "dim_segmento[grupo_pares] IN grupos )"
    )


# ---- Piezas de DAX para dibujar SVG ---------------------------------------------------------
# Los números se escriben a mano (parte entera, coma, decimales) para no depender de la
# configuración regional de FORMAT; las coordenadas van en píxeles enteros por la misma razón.

_ids = itertools.count()


def cadena(valor: str) -> str:
    """Literal de texto DAX."""
    return '"' + valor.replace('"', '""') + '"'


def numero(expresion: str, decimales: int) -> str:
    i = next(_ids)
    escala = 10**decimales
    fraccion = (
        f' & "," & RIGHT ( "{"0" * decimales}" & FORMAT ( _f{i}, "0" ), {decimales} )'
        if decimales
        else ""
    )
    return (
        f"( VAR _x{i} = {expresion} VAR _v{i} = ROUND ( _x{i}, {decimales} ) "
        f"VAR _a{i} = ABS ( _v{i} ) VAR _e{i} = TRUNC ( _a{i} ) "
        f"VAR _f{i} = ROUND ( ( _a{i} - _e{i} ) * {escala}, 0 ) "
        f'RETURN IF ( ISBLANK ( _x{i} ), "–", IF ( _v{i} < 0, "−" ) & FORMAT ( _e{i}, "0" )'
        f"{fraccion} ) )"
    )


def porcentaje(expresion: str, decimales: int = 2) -> str:
    return (
        f'IF ( ISBLANK ( {expresion} ), "–", {numero(f"( {expresion} ) * 100", decimales)} & " %" )'
    )


def pixel(expresion: str) -> str:
    return f'FORMAT ( ROUND ( {expresion}, 0 ), "0" )'


def mes_texto(fecha: str) -> str:
    meses = ", ".join(f'{n + 1}, "{m}"' for n, m in enumerate(MESES))
    return f'SWITCH ( MONTH ( {fecha} ), {meses} ) & " " & YEAR ( {fecha} )'


def texto_xml(expresion: str) -> str:
    """Texto de los datos (nombres de entidades) apto para ir dentro del SVG."""
    return f'SUBSTITUTE ( SUBSTITUTE ( {expresion}, "&", "&amp;" ), "<", "&lt;" )'


class Dax(str):
    """Valor de atributo que es una expresión DAX, no un literal."""


def elemento(nombre: str, atributos: dict, contenido: str | None = None) -> str:
    """Un elemento SVG como concatenación DAX. contenido es una expresión DAX de texto."""
    partes = [cadena(f"<{nombre}")]
    for clave, valor in atributos.items():
        clave = clave.replace("_", "-")
        if isinstance(valor, Dax):
            partes += [cadena(f" {clave}='"), valor, cadena("'")]
        else:
            partes.append(cadena(f" {clave}='{valor}'"))
    if contenido is None:
        partes.append(cadena("/>"))
    else:
        partes += [cadena(">"), contenido, cadena(f"</{nombre}>")]
    return " & ".join(partes)


def texto_svg(x, y, contenido: str, tamano: int, color: str, peso: int = 400, **otros) -> str:
    return elemento(
        "text",
        {"x": x, "y": y, "font_size": tamano, "fill": color, "font_weight": peso, **otros},
        contenido,
    )


def medida_svg(variables: str, contenido: str, ancho: int, alto: int) -> str:
    """Medida que devuelve el SVG como imagen (dataCategory ImageUrl)."""
    cabecera = (
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{ancho}' height='{alto}' "
        f"viewBox='0 0 {ancho} {alto}' font-family='Segoe UI, sans-serif'>"
    )
    return (
        f'{variables}\nVAR _svg = {cadena(cabecera)} & {contenido} & "</svg>"\n'
        'RETURN "data:image/svg+xml;utf8," & '
        'SUBSTITUTE ( SUBSTITUTE ( _svg, "%", "%25" ), "#", "%23" )'
    )


@dataclass
class Kpi:
    nombre: str
    etiqueta: str
    valor: str  # DAX con {f}: el valor al cierre de ese mes
    formato: str  # pct, decimal, entero, miles_millones, millones
    peor_si: str | None  # "sube", "baja" o None (neutro)


def valor_kpi(expresion: str, formato: str) -> str:
    if formato == "pct":
        return porcentaje(expresion)
    if formato == "decimal":
        return numero(expresion, 2)
    if formato == "entero":
        return numero(expresion, 0)
    if formato == "miles_millones":
        return f'{numero(f"( {expresion} ) / 1e9", 1)} & " mil M"'
    return f'{numero(f"( {expresion} ) / 1e6", 1)} & " M"'


def medida_kpi(kpi: Kpi, ancho: int, alto: int) -> str:
    """Tarjeta: etiqueta, valor del último mes, cambio frente al mismo mes del año anterior y
    tendencia de 24 meses."""
    x0, y0, w, h = ancho - 92, 24, 80, alto - 42
    con_tendencia = ancho >= 200
    valor = kpi.valor
    if kpi.formato == "pct":
        delta = f'{numero("ABS ( _act - _ant ) * 100", 2)} & " pp"'
        cambio = "_act - _ant"
    elif kpi.formato in ("decimal", "entero"):
        delta = numero("ABS ( _act - _ant )", 2 if kpi.formato == "decimal" else 0)
        cambio = "_act - _ant"
    else:
        delta = f'{numero("ABS ( DIVIDE ( _act, _ant ) - 1 ) * 100", 1)} & " %"'
        cambio = "_act - _ant"
    if kpi.peor_si == "sube":
        color = (
            f'IF ( {cambio} = 0, "{TEXTO_SECUNDARIO}", '
            f'IF ( {cambio} > 0, "{EMPEORA}", "{MEJORA}" ) )'
        )
    elif kpi.peor_si == "baja":
        color = (
            f'IF ( {cambio} = 0, "{TEXTO_SECUNDARIO}", '
            f'IF ( {cambio} < 0, "{EMPEORA}", "{MEJORA}" ) )'
        )
    else:
        color = f'"{TEXTO_SECUNDARIO}"'
    variables = "\n".join(
        [
            "VAR _fin = MAX ( dim_tiempo[fecha_corte] )",
            "VAR _fant = EOMONTH ( _fin, -12 )",
            f"VAR _act = {valor.format(f='_fin')}",
            f"VAR _ant = {valor.format(f='_fant')}",
            "VAR _meses = FILTER ( ALL ( dim_tiempo[fecha_corte] ), "
            "dim_tiempo[fecha_corte] <= _fin && dim_tiempo[fecha_corte] > EOMONTH ( _fin, -24 ) )",
            'VAR _serie = FILTER ( ADDCOLUMNS ( _meses, "@v", '
            f"VAR _d = dim_tiempo[fecha_corte] RETURN {valor.format(f='_d')} ), "
            "NOT ISBLANK ( [@v] ) )",
            "VAR _n = COUNTROWS ( _serie )",
            "VAR _min = MINX ( _serie, [@v] )",
            "VAR _max = MAXX ( _serie, [@v] )",
            "VAR _rango = IF ( _max = _min, 1, _max - _min )",
            "VAR _puntos = CONCATENATEX ( _serie, "
            "VAR _d = dim_tiempo[fecha_corte] "
            "VAR _i = COUNTROWS ( FILTER ( _serie, dim_tiempo[fecha_corte] < _d ) ) "
            f'RETURN {pixel(f"{x0} + _i * {w} / MAX ( _n - 1, 1 )")} & "," & '
            f"{pixel(f'{y0} + {h} - ( [@v] - _min ) / _rango * {h}')}, "
            '" ", dim_tiempo[fecha_corte], ASC )',
            "VAR _ultimo = MAXX ( TOPN ( 1, _serie, dim_tiempo[fecha_corte], DESC ), [@v] )",
            f"VAR _yultimo = {pixel(f'{y0} + {h} - ( _ultimo - _min ) / _rango * {h}')}",
        ]
    )
    flecha = 'IF ( _act - _ant > 0, "▲ ", IF ( _act - _ant < 0, "▼ ", "" ) )'
    contenido = " & ".join(
        [
            texto_svg(
                12,
                18,
                cadena(kpi.etiqueta.upper()),
                10,
                TEXTO_SECUNDARIO,
                600,
                letter_spacing="0.6",
            ),
            texto_svg(12, 50, valor_kpi("_act", kpi.formato), 24, TEXTO, 600),
            'IF ( ISBLANK ( _ant ) || ISBLANK ( _act ), "", '
            + texto_svg(
                12,
                alto - 6,
                f'IF ( _act = _ant, "sin cambio", {flecha} & {delta} ) & " vs. " & '
                f"{mes_texto('_fant')}",
                11,
                Dax(color),
            )
            + " )",
        ]
    )
    if con_tendencia:
        contenido += " & " + " & ".join(
            [
                elemento(
                    "polygon",
                    {
                        "points": Dax(f'_puntos & " {x0 + w},{y0 + h} {x0},{y0 + h}"'),
                        "fill": TEXTO,
                        "fill_opacity": "0.06",
                    },
                ),
                elemento(
                    "polyline",
                    {
                        "points": Dax("_puntos"),
                        "fill": "none",
                        "stroke": TEXTO,
                        "stroke_width": "1.6",
                        "stroke_linejoin": "round",
                    },
                ),
                elemento("circle", {"cx": x0 + w, "cy": Dax("_yultimo"), "r": 3, "fill": TEXTO}),
            ]
        )
    return medida_svg(variables, contenido, ancho, alto)


def medida_pendientes(ancho: int, alto: int) -> str:
    """Cambio de cuatro indicadores entre 2019 y el último año completo, una línea por segmento.
    No depende del filtro de fechas: compara siempre los mismos dos años."""
    indicadores = ["Morosidad", "ROA", "Solvencia", "Liquidez"]
    columna = (ancho - 16) / len(indicadores)
    arriba, abajo = 30, alto - 22
    variables = [
        "VAR _anio = MAXX ( FILTER ( ALL ( dim_tiempo ), dim_tiempo[mes] = 12 ), dim_tiempo[anio] )"
    ]
    contenido = []
    for k, indicador in enumerate(indicadores):
        valores = []
        for s, segmento in enumerate(SEGMENTOS):
            for anio, sufijo in (("2019", "a"), ("_anio", "b")):
                nombre = f"_v{k}{s}{sufijo}"
                variables.append(
                    f"VAR {nombre} = CALCULATE ( [{indicador}], REMOVEFILTERS ( dim_tiempo ), "
                    f"dim_tiempo[anio] = {anio}, REMOVEFILTERS ( dim_segmento ), "
                    f'dim_segmento[segmento] = "{segmento}" )'
                )
                valores.append(nombre)
        lista = ", ".join(valores)
        variables += [
            f"VAR _min{k} = MINX ( {{ {lista} }}, [Value] )",
            f"VAR _max{k} = MAXX ( {{ {lista} }}, [Value] )",
            f"VAR _r{k} = IF ( _max{k} = _min{k}, 1, _max{k} - _min{k} )",
        ]
        xa, xb = round(8 + k * columna + 22), round(8 + (k + 1) * columna - 30)
        contenido.append(
            texto_svg(round(8 + k * columna + 10), 14, cadena(indicador), 11, TEXTO_SECUNDARIO, 600)
        )
        contenido.append(
            texto_svg(xa, alto - 4, cadena("2019"), 10, TEXTO_TENUE, text_anchor="middle")
        )
        contenido.append(texto_svg(xb, alto - 4, "_anio", 10, TEXTO_TENUE, text_anchor="middle"))
        for s, (_, color) in enumerate(SEGMENTOS.values()):
            ya = pixel(f"{arriba} + ( _max{k} - _v{k}{s}a ) / _r{k} * {abajo - arriba}")
            yb = pixel(f"{arriba} + ( _max{k} - _v{k}{s}b ) / _r{k} * {abajo - arriba}")
            trazo = " & ".join(
                [
                    elemento(
                        "line",
                        {
                            "x1": xa,
                            "y1": Dax(ya),
                            "x2": xb,
                            "y2": Dax(yb),
                            "stroke": color,
                            "stroke_width": 2,
                        },
                    ),
                    elemento("circle", {"cx": xa, "cy": Dax(ya), "r": 3.5, "fill": color}),
                    elemento("circle", {"cx": xb, "cy": Dax(yb), "r": 3.5, "fill": color}),
                ]
            )
            contenido.append(f'IF ( ISBLANK ( _v{k}{s}a ) || ISBLANK ( _v{k}{s}b ), "", {trazo} )')
    return medida_svg("\n".join(variables), " & ".join(contenido), ancho, alto)


def medida_sensibilidad(ancho: int, alto: int) -> str:
    """Solvencia actual y en los dos escenarios por segmento, con el percentil 10 histórico."""
    filas = list(SEGMENTOS.items())
    x0, ancho_barra = 110, ancho - 110 - 70
    alto_fila = (alto - 24) / len(filas)
    barras = [
        ("Actual", "base", TEXTO),
        ("Morosidad +2 pp", "moderado", "#9aa4b1"),
        ("Morosidad +5 pp", "severo", "#eb6263"),
    ]
    variables = []
    contenido = []
    for s, (segmento, _) in enumerate(filas):
        filtro = f'REMOVEFILTERS ( dim_segmento ), dim_segmento[segmento] = "{segmento}"'
        variables += [
            f"VAR _b{s} = CALCULATE ( [Solvencia base (sensibilidad, último mes)], {filtro} )",
            f"VAR _moderado{s} = CALCULATE ( [Solvencia estresada (último mes)], "
            f'{SENS}[escenario] = "moderado", {filtro} )',
            f"VAR _severo{s} = CALCULATE ( [Solvencia estresada (último mes)], "
            f'{SENS}[escenario] = "severo", {filtro} )',
            f"VAR _p{s} = CALCULATE ( [P10 histórico de solvencia (último mes)], {filtro} )",
        ]
    variables.append(
        "VAR _tope = MAXX ( { "
        + ", ".join(f"_b{s}" for s in range(len(filas)))
        + " }, [Value] ) * 1.1"
    )
    for i, (nombre, _, color) in enumerate(barras):
        contenido.append(
            elemento(
                "rect",
                {"x": x0 + i * 120, "y": 2, "width": 10, "height": 10, "rx": 2, "fill": color},
            )
        )
        contenido.append(texto_svg(x0 + i * 120 + 16, 11, cadena(nombre), 10, TEXTO_SECUNDARIO))
    for s, (_, (etiqueta, _)) in enumerate(filas):
        y = round(24 + s * alto_fila)
        contenido.append(texto_svg(0, y + 20, cadena(etiqueta), 11, TEXTO_SECUNDARIO))
        for i, (_, escenario, color) in enumerate(barras):
            variable = f"_b{s}" if escenario == "base" else f"_{escenario}{s}"
            yb = y + 6 + i * 10
            contenido.append(
                elemento(
                    "rect",
                    {
                        "x": x0,
                        "y": yb,
                        "height": 8,
                        "rx": 2,
                        "fill": color,
                        "width": Dax(pixel(f"{variable} / _tope * {ancho_barra}")),
                    },
                )
            )
            contenido.append(
                texto_svg(
                    x0 + ancho_barra + 12,
                    yb + 8,
                    porcentaje(variable, 1),
                    9,
                    TEXTO_SECUNDARIO,
                )
            )
        marca = pixel(f"{x0} + _p{s} / _tope * {ancho_barra}")
        contenido.append(
            elemento(
                "line",
                {
                    "x1": Dax(marca),
                    "x2": Dax(marca),
                    "y1": y + 2,
                    "y2": y + 40,
                    "stroke": TEXTO,
                    "stroke_width": 2,
                },
            )
        )
    return medida_svg("\n".join(variables), " & ".join(contenido), ancho, alto)


def medida_calendario(ancho: int, alto: int) -> str:
    """Morosidad de cada mes (filas: años; columnas: meses), en una escala de un solo tono."""
    izquierda, arriba, abajo = 38, 26, 18
    ancho_celda = (ancho - izquierda) / 12
    bajo, alto_color = RAMPA
    rgb_bajo = [int(bajo[i : i + 2], 16) for i in (1, 3, 5)]
    rgb_alto = [int(alto_color[i : i + 2], 16) for i in (1, 3, 5)]
    canales = ' & "," & '.join(
        pixel(f"{a} + _k * {b - a}") for a, b in zip(rgb_bajo, rgb_alto, strict=True)
    )
    variables = "\n".join(
        [
            'VAR _t = FILTER ( ADDCOLUMNS ( VALUES ( dim_tiempo[fecha_corte] ), "@v", '
            "[Morosidad] ), NOT ISBLANK ( [@v] ) )",
            "VAR _min = MINX ( _t, [@v] )",
            "VAR _max = MAXX ( _t, [@v] )",
            "VAR _rango = IF ( _max = _min, 1, _max - _min )",
            "VAR _a0 = YEAR ( MINX ( _t, dim_tiempo[fecha_corte] ) )",
            "VAR _a1 = YEAR ( MAXX ( _t, dim_tiempo[fecha_corte] ) )",
            f"VAR _alto = ( {alto - arriba - abajo} ) / MAX ( _a1 - _a0 + 1, 1 )",
            "VAR _celdas = CONCATENATEX ( _t, "
            "VAR _d = dim_tiempo[fecha_corte] "
            "VAR _k = ( [@v] - _min ) / _rango "
            "RETURN "
            + elemento(
                "rect",
                {
                    "x": Dax(pixel(f"{izquierda} + ( MONTH ( _d ) - 1 ) * {ancho_celda}")),
                    "y": Dax(pixel(f"{arriba} + ( YEAR ( _d ) - _a0 ) * _alto")),
                    "width": round(ancho_celda - 3),
                    "height": Dax(pixel("_alto - 3")),
                    "rx": 2,
                    "fill": Dax(f'"rgb(" & {canales} & ")"'),
                },
            )
            + ', "" )',
            "VAR _anios = CONCATENATEX ( GENERATESERIES ( _a0, _a1, 1 ), "
            + texto_svg(
                0,
                Dax(pixel(f"{arriba} + ( [Value] - _a0 ) * _alto + _alto / 2 + 3")),
                "[Value]",
                9,
                TEXTO_SECUNDARIO,
            )
            + ', "" )',
        ]
    )
    meses = " & ".join(
        texto_svg(
            round(izquierda + (m + 0.5) * ancho_celda - 2),
            16,
            cadena(nombre),
            9,
            TEXTO_TENUE,
            text_anchor="middle",
        )
        for m, nombre in enumerate(MESES)
    )
    rango = texto_svg(
        ancho,
        alto - 3,
        f'"mín. " & {porcentaje("_min", 1)} & "   ·   máx. " & {porcentaje("_max", 1)}',
        9,
        TEXTO_SECUNDARIO,
        text_anchor="end",
    )
    return medida_svg(variables, f"{meses} & _anios & _celdas & {rango}", ancho, alto)


SIN_ENTIDAD = "Elige una cooperativa en el filtro de arriba"


def medida_posicion(ancho: int, alto: int) -> str:
    """Percentil de riesgo de cada indicador de la entidad frente a sus pares, con su valor."""
    x0, x1 = 170, ancho - 120
    paso = 42
    nombres = ", ".join(f'"{k}", "{v}"' for k, v in NOMBRE_ALERTA.items())
    variables = "\n".join(
        [
            "VAR _hay = HASONEVALUE ( dim_entidad[ruc] )",
            "VAR _f = CALCULATE ( MAX ( fct_alertas_riesgo[fecha_corte] ), "
            "REMOVEFILTERS ( fct_alertas_riesgo[indicador] ) )",
            "VAR _t = FILTER ( CALCULATETABLE ( SUMMARIZE ( fct_alertas_riesgo, "
            "fct_alertas_riesgo[indicador], fct_alertas_riesgo[percentil_riesgo], "
            "fct_alertas_riesgo[valor], fct_alertas_riesgo[semaforo] ), "
            "dim_tiempo[fecha_corte] = _f ), "
            "NOT ISBLANK ( fct_alertas_riesgo[percentil_riesgo] ) )",
        ]
    )
    pos = f"{x0} + _p * {x1 - x0}"
    fila = " & ".join(
        [
            texto_svg(0, Dax(pixel("_y + 5")), f"SWITCH ( _ind, {nombres}, _ind )", 12, TEXTO),
            elemento(
                "rect",
                {
                    "x": x0,
                    "y": Dax(pixel("_y - 3")),
                    "width": x1 - x0,
                    "height": 6,
                    "rx": 3,
                    "fill": BANDA,
                },
            ),
            elemento(
                "rect",
                {
                    "x": round(x0 + 0.75 * (x1 - x0)),
                    "y": Dax(pixel("_y - 3")),
                    "width": round(0.15 * (x1 - x0)),
                    "height": 6,
                    "fill": ESTADO["amarillo"],
                    "fill_opacity": "0.35",
                },
            ),
            elemento(
                "rect",
                {
                    "x": round(x0 + 0.9 * (x1 - x0)),
                    "y": Dax(pixel("_y - 3")),
                    "width": round(0.1 * (x1 - x0)),
                    "height": 6,
                    "rx": 3,
                    "fill": ESTADO["rojo"],
                    "fill_opacity": "0.45",
                },
            ),
            elemento(
                "circle",
                {
                    "cx": Dax(pixel(pos)),
                    "cy": Dax(pixel("_y")),
                    "r": 7,
                    "fill": Dax("_color"),
                    "stroke": PANEL,
                    "stroke_width": 2,
                },
            ),
            texto_svg(x1 + 16, Dax(pixel("_y + 5")), porcentaje("_valor"), 12, TEXTO, 600),
            texto_svg(
                ancho - 6,
                Dax(pixel("_y + 5")),
                f'"P" & {numero("_p * 100", 0)}',
                11,
                TEXTO_SECUNDARIO,
                text_anchor="end",
            ),
        ]
    )
    filas = (
        "CONCATENATEX ( _t, "
        "VAR _ind = fct_alertas_riesgo[indicador] "
        "VAR _p = fct_alertas_riesgo[percentil_riesgo] "
        "VAR _valor = fct_alertas_riesgo[valor] "
        'VAR _color = SWITCH ( fct_alertas_riesgo[semaforo], "rojo", '
        f'"{ESTADO["rojo"]}", "amarillo", "{ESTADO["amarillo"]}", "{ESTADO["verde"]}" ) '
        "VAR _i = COUNTROWS ( FILTER ( _t, fct_alertas_riesgo[percentil_riesgo] > _p || "
        "( fct_alertas_riesgo[percentil_riesgo] = _p && fct_alertas_riesgo[indicador] < _ind ) ) ) "
        f"VAR _y = 44 + _i * {paso} "
        f'RETURN {fila}, "" )'
    )
    encabezado = " & ".join(
        [
            texto_svg(x0, 16, cadena("menos riesgo"), 10, TEXTO_TENUE),
            texto_svg(x1, 16, cadena("más riesgo"), 10, TEXTO_TENUE, text_anchor="end"),
            texto_svg(x1 + 16, 16, cadena("VALOR"), 9, TEXTO_TENUE, 600),
            texto_svg(ancho - 6, 16, cadena("PERCENTIL"), 9, TEXTO_TENUE, 600, text_anchor="end"),
        ]
    )
    vacio = texto_svg(
        ancho // 2, alto // 2, cadena(SIN_ENTIDAD), 13, TEXTO_SECUNDARIO, text_anchor="middle"
    )
    return medida_svg(variables, f"IF ( _hay, {encabezado} & {filas}, {vacio} )", ancho, alto)


def medida_ficha(ancho: int, alto: int) -> str:
    """Ficha de la entidad elegida: nombre, segmento, último mes y cifras clave."""
    segmentos = ", ".join(f'"{k}", "{v[0]}"' for k, v in SEGMENTOS.items())
    variables = "\n".join(
        [
            "VAR _hay = HASONEVALUE ( dim_entidad[ruc] )",
            "VAR _f = CALCULATE ( MAX ( fct_alertas_riesgo[fecha_corte] ), "
            "REMOVEFILTERS ( fct_alertas_riesgo[indicador] ) )",
            "VAR _completo = SELECTEDVALUE ( dim_entidad[razon_social] )",
            # Los nombres largos se cortan para no pisar las cifras de la derecha.
            'VAR _nombre = IF ( LEN ( _completo ) > 50, LEFT ( _completo, 48 ) & "…", _completo )',
            "VAR _segmento = SELECTEDVALUE ( dim_entidad[segmento_actual] )",
            "VAR _camel = CALCULATE ( AVERAGE ( fct_puntaje_camel[puntaje_compuesto] ), "
            "dim_tiempo[fecha_corte] = _f )",
            "VAR _rojos = CALCULATE ( MAX ( fct_puntaje_camel[indicadores_en_rojo] ), "
            "dim_tiempo[fecha_corte] = _f )",
            "VAR _amarillos = CALCULATE ( MAX ( fct_puntaje_camel[indicadores_en_amarillo] ), "
            "dim_tiempo[fecha_corte] = _f )",
            "VAR _activo = CALCULATE ( SUM ( fct_indicadores_mensuales[solvencia_denominador] ), "
            "dim_tiempo[fecha_corte] = _f )",
        ]
    )
    cifras = [
        ("PUNTAJE CAMEL", numero("_camel", 2), "1 mejor · 5 peor"),
        ("EN ROJO", numero("_rojos", 0), "indicadores"),
        ("EN AMARILLO", numero("_amarillos", 0), "indicadores"),
        ("ACTIVO", f'{numero("_activo / 1e6", 1)} & " M"', "USD"),
    ]
    partes = [
        texto_svg(20, 36, texto_xml("_nombre"), 18, TEXTO, 600),
        texto_svg(
            20,
            62,
            f'SWITCH ( _segmento, {segmentos}, _segmento ) & "  ·  último mes reportado: " & '
            f"{mes_texto('_f')}",
            12,
            TEXTO_SECUNDARIO,
        ),
    ]
    for i, (etiqueta, valor, nota) in enumerate(cifras):
        x = ancho - 4 * 150 + i * 150
        partes += [
            texto_svg(x, 24, cadena(etiqueta), 9, TEXTO_SECUNDARIO, 600, letter_spacing="0.6"),
            texto_svg(x, 54, valor, 22, TEXTO, 600),
            texto_svg(x, 72, cadena(nota), 10, TEXTO_TENUE),
        ]
    vacio = texto_svg(20, alto // 2 + 6, cadena(SIN_ENTIDAD), 14, TEXTO_SECUNDARIO)
    return medida_svg(variables, f"IF ( _hay, {' & '.join(partes)}, {vacio} )", ancho, alto)


def medida_tooltip(ancho: int, alto: int) -> str:
    """Tooltip de los gráficos de líneas: el mes, su evento y cuatro indicadores con su cambio."""
    eventos = (
        '"pandemia", "Pandemia", "alza_morosidad", "Alza de morosidad", '
        '"crisis_energetica", "Crisis energética"'
    )
    filas = [("Morosidad", "sube"), ("Solvencia", "baja"), ("Liquidez", "baja"), ("ROA", "baja")]
    variables = [
        "VAR _f = MAX ( dim_tiempo[fecha_corte] )",
        "VAR _fant = EOMONTH ( _f, -12 )",
        "VAR _evento = CALCULATE ( SELECTEDVALUE ( dim_tiempo[evento] ), "
        "dim_tiempo[fecha_corte] = _f )",
    ]
    partes = [
        elemento(
            "rect",
            {
                "x": 0.5,
                "y": 0.5,
                "width": ancho - 1,
                "height": alto - 1,
                "rx": 10,
                "fill": PANEL,
                "stroke": BORDE_PANEL,
            },
        ),
        texto_svg(16, 28, mes_texto("_f"), 14, TEXTO, 600),
        'IF ( ISBLANK ( _evento ), "", '
        + texto_svg(
            ancho - 16,
            28,
            f"SWITCH ( _evento, {eventos}, _evento )",
            10,
            "#fbb315",
            600,
            text_anchor="end",
        )
        + " )",
        texto_svg(16, 52, cadena("INDICADOR"), 9, TEXTO_TENUE, 600),
        texto_svg(
            ancho - 16, 52, cadena("VS. AÑO ANTERIOR"), 9, TEXTO_TENUE, 600, text_anchor="end"
        ),
    ]
    for i, (indicador, peor_si) in enumerate(filas):
        y = 78 + i * 28
        variables += [
            f"VAR _a{i} = CALCULATE ( [{indicador}], dim_tiempo[fecha_corte] = _f )",
            f"VAR _b{i} = CALCULATE ( [{indicador}], dim_tiempo[fecha_corte] = _fant )",
        ]
        comparacion = ">" if peor_si == "sube" else "<"
        color = f'IF ( _a{i} - _b{i} {comparacion} 0, "{EMPEORA}", "{MEJORA}" )'
        partes += [
            texto_svg(16, y, cadena(indicador), 12, TEXTO_SECUNDARIO),
            texto_svg(170, y, porcentaje(f"_a{i}"), 13, TEXTO, 600, text_anchor="end"),
            f'IF ( ISBLANK ( _b{i} ), "", '
            + texto_svg(
                ancho - 16,
                y,
                f'IF ( _a{i} > _b{i}, "▲ ", IF ( _a{i} < _b{i}, "▼ ", "" ) ) & '
                f'{numero(f"ABS ( _a{i} - _b{i} ) * 100", 2)} & " pp"',
                11,
                Dax(color),
                text_anchor="end",
            )
            + " )",
        ]
    return medida_svg("\n".join(variables), " & ".join(partes), ancho, alto)


# ---- Distribución de las páginas ------------------------------------------------------------
# Rectángulos (x, y, ancho, alto) de los paneles; las medidas SVG usan los mismos tamaños.


def fila(y: int, alto: int, columnas: int) -> list[tuple[int, int, int, int]]:
    ancho = (ANCHO - 2 * MARGEN - (columnas - 1) * SEPARACION) // columnas
    return [(MARGEN + c * (ancho + SEPARACION), y, ancho, alto) for c in range(columnas)]


def interior(rect: tuple[int, int, int, int], subtitulo: bool = True) -> tuple[int, int, int, int]:
    """Zona del visual dentro de un panel, debajo del título (y del subtítulo)."""
    x, y, w, h = rect
    arriba = 56 if subtitulo else 40
    return (x + 10, y + arriba, w - 20, h - arriba - 8)


def recorte(rect: tuple[int, int, int, int], margen: int = 4) -> tuple[int, int, int, int]:
    x, y, w, h = rect
    return (x + margen, y + margen, w - 2 * margen, h - 2 * margen)


FILTRO_PERIODO = (ANCHO - MARGEN - 300, 12, 300, 60)
FILTRO_SEGMENTO = (FILTRO_PERIODO[0] - SEPARACION - 200, 12, 200, 60)
FILTRO_COOPERATIVA = (FILTRO_PERIODO[0] - SEPARACION - 464, 12, 464, 60)

TARJETAS_5 = fila(Y_CONTENIDO, 108, 5)
TARJETAS_4 = fila(Y_CONTENIDO, 108, 4)
Y2 = Y_CONTENIDO + 108 + SEPARACION
IZQ_ANCHO = 812
DER_X = MARGEN + IZQ_ANCHO + SEPARACION
DER_ANCHO = ANCHO - MARGEN - DER_X
MITAD = (ANCHO - 2 * MARGEN - SEPARACION) // 2

R_MOROSIDAD = (MARGEN, Y2, IZQ_ANCHO, 292)
R_CALENDARIO = (DER_X, Y2, DER_ANCHO, 292)
Y3 = Y2 + 292 + SEPARACION
R_PENDIENTES = (MARGEN, Y3, 616, Y_FIN - Y3)
R_CONCENTRACION = (MARGEN + 616 + SEPARACION, Y3, ANCHO - 2 * MARGEN - 616 - SEPARACION, Y_FIN - Y3)

ALTO_SEG = (Y_FIN - Y_CONTENIDO - SEPARACION) // 2
R_SEGMENTOS = fila(Y_CONTENIDO, ALTO_SEG, 3) + fila(
    Y_CONTENIDO + ALTO_SEG + SEPARACION, ALTO_SEG, 3
)

ALTO_MEDIO = (Y_FIN - Y2 - SEPARACION) // 2
R_COMPOSICION = (MARGEN, Y2, IZQ_ANCHO, ALTO_MEDIO)
R_MICRO = (MARGEN, Y2 + ALTO_MEDIO + SEPARACION, IZQ_ANCHO, ALTO_MEDIO)
R_PROVINCIAS = (DER_X, Y2, DER_ANCHO, Y_FIN - Y2)

R_ROJOS = (MARGEN, Y2, 616, ALTO_MEDIO)
R_CAMEL = (MARGEN + 616 + SEPARACION, Y2, ANCHO - 2 * MARGEN - 616 - SEPARACION, ALTO_MEDIO)
R_SENSIBILIDAD = (MARGEN, Y2 + ALTO_MEDIO + SEPARACION, 616, ALTO_MEDIO)
R_DISTRIBUCION = (R_CAMEL[0], R_SENSIBILIDAD[1], R_CAMEL[2], ALTO_MEDIO)

R_FICHA = (MARGEN, Y_CONTENIDO, ANCHO - 2 * MARGEN, 96)
YB = Y_CONTENIDO + 96 + SEPARACION
R_POSICION = (MARGEN, YB, 616, Y_FIN - YB)
ALTO_B = (Y_FIN - YB - SEPARACION) // 2
R_MOROSIDAD_ENTIDAD = (MARGEN + 616 + SEPARACION, YB, ANCHO - 2 * MARGEN - 616 - SEPARACION, ALTO_B)
R_CAMEL_ENTIDAD = (R_MOROSIDAD_ENTIDAD[0], YB + ALTO_B + SEPARACION, R_MOROSIDAD_ENTIDAD[2], ALTO_B)

TOOLTIP = (320, 196)
# Zona de la cifra y de la línea dentro del panel de concentración.
HHI_TARJETA = (R_CONCENTRACION[0] + 4, R_CONCENTRACION[1] + 44, 180, R_CONCENTRACION[3] - 52)
HHI_LINEA = (
    R_CONCENTRACION[0] + 190,
    R_CONCENTRACION[1] + 44,
    R_CONCENTRACION[2] - 200,
    R_CONCENTRACION[3] - 52,
)


def tamano_svg(rect: tuple[int, int, int, int]) -> tuple[int, int]:
    return rect[2], rect[3]


EN_MES = "CALCULATE ( [{m}], dim_tiempo[fecha_corte] = {{f}} )"
DOCE_MESES = (
    "CALCULATE ( [{m}], FILTER ( ALL ( dim_tiempo[fecha_corte] ), "
    "dim_tiempo[fecha_corte] > EOMONTH ( {{f}}, -12 ) && dim_tiempo[fecha_corte] <= {{f}} ) )"
)
KPIS = {
    "resumen": [
        Kpi("Tarjeta morosidad", "Morosidad", EN_MES.format(m="Morosidad"), "pct", "sube"),
        Kpi("Tarjeta solvencia", "Solvencia aprox.", EN_MES.format(m="Solvencia"), "pct", "baja"),
        Kpi("Tarjeta liquidez", "Liquidez", EN_MES.format(m="Liquidez"), "pct", "baja"),
        Kpi("Tarjeta ROA", "ROA", EN_MES.format(m="ROA"), "pct", "baja"),
        Kpi(
            "Tarjeta eficiencia",
            "Eficiencia operativa",
            EN_MES.format(m="Eficiencia"),
            "pct",
            "sube",
        ),
    ],
    "credito": [
        Kpi(
            "Tarjeta monto concedido",
            "Monto concedido, 12 meses",
            DOCE_MESES.format(m="Monto concedido"),
            "miles_millones",
            None,
        ),
        Kpi(
            "Tarjeta operaciones",
            "Operaciones, 12 meses",
            DOCE_MESES.format(m="Operaciones concedidas"),
            "millones",
            None,
        ),
        Kpi(
            "Tarjeta peso del consumo",
            "Consumo en la cartera",
            EN_MES.format(m="Mezcla consumo"),
            "pct",
            None,
        ),
        Kpi(
            "Tarjeta peso del microcrédito",
            "Microcrédito en la cartera",
            EN_MES.format(m="Mezcla microcrédito"),
            "pct",
            None,
        ),
    ],
    "riesgos": [
        Kpi(
            "Tarjeta rojos",
            "Entidades con 3 o más rojos",
            EN_MES.format(m="Entidades con 3 o más rojos"),
            "entero",
            "sube",
        ),
        Kpi(
            "Tarjeta CAMEL",
            "Puntaje CAMEL promedio",
            EN_MES.format(m="Puntaje CAMEL"),
            "decimal",
            "sube",
        ),
        Kpi(
            "Tarjeta bajo P10",
            "Bajo el P10, escenario severo",
            EN_MES.format(m="Entidades bajo el P10 histórico, escenario severo"),
            "entero",
            "sube",
        ),
        Kpi(
            "Tarjeta patrimonio negativo",
            "Patrimonio negativo, severo",
            EN_MES.format(m="Entidades con patrimonio negativo, escenario severo"),
            "entero",
            "sube",
        ),
    ],
}
KPI_HHI = Kpi("Tarjeta HHI", "HHI del activo", EN_MES.format(m="HHI del activo"), "entero", "sube")


def medidas() -> list[tuple[str, str, str, str, str]]:
    """(nombre, DAX, formato, carpeta, categoría de datos). Razón de sumas sobre numeradores y
    denominadores; las medidas de imagen devuelven un SVG."""
    lista = [
        (n, razon_de_sumas(c), "0.00%", f"Indicadores\\{carpeta}", "")
        for c, n, carpeta in INDICADORES
    ]
    cartera_14 = f'fct_volumen_credito[tipo_operacion] = "{CARTERA_14}"'
    en_sistema = 'fct_concentracion[ambito] = "SISTEMA"'
    estresado = (
        f"DIVIDE ( SUM ( {SENS}[patrimonio] ) - SUM ( {SENS}[perdida] ), "
        f"SUM ( {SENS}[activo] ) - SUM ( {SENS}[perdida] ) )"
    )
    lista += [
        ("Entidades", "DISTINCTCOUNT ( fct_indicadores_mensuales[ruc] )", "#,0", "Sistema", ""),
        (
            "Último corte",
            "MAX ( fct_indicadores_mensuales[fecha_corte] )",
            "mmmm yyyy",
            "Sistema",
            "",
        ),
        (
            "Periodo de estrés",
            "IF ( NOT ISBLANK ( SELECTEDVALUE ( dim_tiempo[evento] ) ), 1 )",
            "0",
            "Sistema",
            "",
        ),
        (
            "Morosidad del grupo de pares",
            de_los_pares("Morosidad", "fct_indicadores_mensuales"),
            "0.00%",
            "Benchmarking",
            "",
        ),
        (
            "Monto concedido",
            f"CALCULATE ( SUM ( fct_volumen_credito[monto_concedido] ), {cartera_14} )",
            "#,0",
            "Crédito",
            "",
        ),
        (
            "Operaciones concedidas",
            f"CALCULATE ( SUM ( fct_volumen_credito[nro_operaciones] ), {cartera_14} )",
            "#,0",
            "Crédito",
            "",
        ),
        (
            "HHI del activo",
            f"CALCULATE ( SUM ( fct_concentracion[hhi_activo] ), {en_sistema} )",
            "#,0",
            "Concentración",
            "",
        ),
        (
            "Entidades con 3 o más rojos",
            "CALCULATE ( COUNTROWS ( fct_puntaje_camel ), "
            "fct_puntaje_camel[indicadores_en_rojo] >= 3 )",
            "#,0",
            "Riesgos",
            "",
        ),
        (
            "Puntaje CAMEL",
            "AVERAGE ( fct_puntaje_camel[puntaje_compuesto] )",
            "0.00",
            "Riesgos",
            "",
        ),
        (
            "Puntaje CAMEL del grupo de pares",
            de_los_pares("Puntaje CAMEL", "fct_puntaje_camel"),
            "0.00",
            "Benchmarking",
            "",
        ),
        (
            "Entidades con puntaje CAMEL (último mes)",
            ultimo_mes("COUNTROWS ( fct_puntaje_camel )"),
            "#,0",
            "Riesgos",
            "",
        ),
        (
            "Solvencia base (sensibilidad, último mes)",
            ultimo_mes(f"DIVIDE ( SUM ( {SENS}[patrimonio] ), SUM ( {SENS}[activo] ) )"),
            "0.00%",
            "Riesgos",
            "",
        ),
        ("Solvencia estresada (último mes)", ultimo_mes(estresado), "0.00%", "Riesgos", ""),
        (
            "P10 histórico de solvencia (último mes)",
            ultimo_mes(f"AVERAGE ( {SENS}[solvencia_p10_historico] )"),
            "0.00%",
            "Riesgos",
            "",
        ),
        (
            "Entidades bajo el P10 histórico, escenario severo",
            f"CALCULATE ( SUM ( {SENS}[entidades_bajo_p10_historico] ), "
            f'{SENS}[escenario] = "severo" )',
            "#,0",
            "Riesgos",
            "",
        ),
        (
            "Entidades con patrimonio negativo, escenario severo",
            f"CALCULATE ( SUM ( {SENS}[entidades_patrimonio_negativo] ), "
            f'{SENS}[escenario] = "severo" )',
            "#,0",
            "Riesgos",
            "",
        ),
    ]
    lista += [
        (
            f"Empeoró · {nombre}",
            ultimo_mes(
                "DIVIDE ( CALCULATE ( COUNTROWS ( fct_alertas_riesgo ), "
                f'fct_alertas_riesgo[indicador] = "{clave}", '
                "fct_alertas_riesgo[deterioro_12m] > 0 ), "
                "CALCULATE ( COUNTROWS ( fct_alertas_riesgo ), "
                f'fct_alertas_riesgo[indicador] = "{clave}", '
                "NOT ISBLANK ( fct_alertas_riesgo[deterioro_12m] ) ) )"
            ),
            "0%",
            "Riesgos\\Deterioro a 12 meses",
            "",
        )
        for clave, nombre in DETERIORO
    ]
    # Una medida por segmento y otra para el sistema, para dar a cada línea su color y grosor.
    for indicador in POR_SEGMENTO + POR_SEGMENTO_EXTRA:
        formato = "#,0" if indicador.startswith("Entidades") else "0.00%"
        lista.append(
            (
                por_segmento(indicador, "Sistema"),
                f"CALCULATE ( [{indicador}], REMOVEFILTERS ( dim_segmento ) )",
                formato,
                "Por segmento",
                "",
            )
        )
        lista += [
            (
                por_segmento(indicador, segmento),
                f"CALCULATE ( [{indicador}], "
                f'KEEPFILTERS ( dim_segmento[segmento] = "{segmento}" ) )',
                formato,
                "Por segmento",
                "",
            )
            for segmento in SEGMENTOS
        ]
    # Imágenes SVG.
    for pagina, kpis in KPIS.items():
        rects = TARJETAS_5 if pagina == "resumen" else TARJETAS_4
        lista += [
            (kpi.nombre, medida_kpi(kpi, *tamano_svg(recorte(r))), "", "Imágenes", "ImageUrl")
            for kpi, r in zip(kpis, rects, strict=True)
        ]
    lista += [
        ("Tarjeta HHI", medida_kpi(KPI_HHI, *tamano_svg(HHI_TARJETA)), "", "Imágenes", "ImageUrl"),
        (
            "Pendientes 2019",
            medida_pendientes(*tamano_svg(interior(R_PENDIENTES))),
            "",
            "Imágenes",
            "ImageUrl",
        ),
        (
            "Sensibilidad por segmento",
            medida_sensibilidad(*tamano_svg(interior(R_SENSIBILIDAD))),
            "",
            "Imágenes",
            "ImageUrl",
        ),
        (
            "Posición frente a los pares",
            medida_posicion(*tamano_svg(interior(R_POSICION))),
            "",
            "Imágenes",
            "ImageUrl",
        ),
        (
            "Ficha de la entidad",
            medida_ficha(*tamano_svg(recorte(R_FICHA))),
            "",
            "Imágenes",
            "ImageUrl",
        ),
        ("Tooltip del mes", medida_tooltip(*TOOLTIP), "", "Imágenes", "ImageUrl"),
        (
            "Calendario de morosidad",
            medida_calendario(*tamano_svg(interior(R_CALENDARIO))),
            "",
            "Imágenes",
            "ImageUrl",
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

# Columnas calculadas: (tabla, nombre, DAX, tipo, ordenar por).
COLUMNAS_CALCULADAS = [
    (
        "fct_puntaje_camel",
        "puntaje_redondeado",
        "ROUND ( fct_puntaje_camel[puntaje_compuesto], 0 )",
        "double",
        None,
    ),
    (
        "dim_tiempo",
        "mes_corto",
        "SWITCH ( dim_tiempo[mes], "
        + ", ".join(f'{n + 1}, "{m}"' for n, m in enumerate(MESES))
        + " )",
        "string",
        "mes",
    ),
    (
        "dim_segmento",
        "etiqueta",
        "SWITCH ( dim_segmento[segmento], "
        + ", ".join(f'"{k}", "{v[0]}"' for k, v in SEGMENTOS.items())
        + " )",
        "string",
        "orden",
    ),
    (
        "dim_tipo_credito",
        "grupo",
        'SWITCH ( dim_tipo_credito[categoria], "consumo", "Consumo", '
        '"microcredito", "Microcrédito", "Otros" )',
        "string",
        "orden_grupo",
    ),
    (
        "fct_alertas_riesgo",
        "grupo",
        'SWITCH ( fct_alertas_riesgo[grupo_pares], "SEGMENTO 1", "Segmento 1 y mutualistas", '
        '"SEGMENTO 2", "Segmento 2", "SEGMENTO 3", "Segmento 3" )',
        "string",
        None,
    ),
    (
        "dim_tipo_credito",
        "orden_grupo",
        'SWITCH ( dim_tipo_credito[categoria], "consumo", 1, "microcredito", 2, 3 )',
        "int64",
        None,
    ),
]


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
        if nombre == "anio":
            lineas.append("\t\tformatString: 0")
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
    for tabla_c, nombre, dax, tipo, ordenar in COLUMNAS_CALCULADAS:
        if tabla_c != tabla:
            continue
        lineas += [f"\tcolumn {nombre} = {dax}", f"\t\tdataType: {tipo}"]
        if ordenar:
            lineas.append(f"\t\tsortByColumn: {ordenar}")
        lineas += [f"\t\tlineageTag: {guid(tabla, nombre)}", "\t\tsummarizeBy: none", ""]
    lineas += [
        f"\tpartition {tabla} = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\t\tlet",
        f'\t\t\t\t    Archivo = RutaMarts & "{tabla}.parquet",',
        '\t\t\t\t    Origen = Parquet.Document(if Text.StartsWith(RutaMarts, "http") '
        "then Binary.Buffer(Web.Contents(Archivo)) else File.Contents(Archivo)),",
        f"\t\t\t\t    Tipos = Table.TransformColumnTypes(Origen, {{{', '.join(tipos_m)}}})",
        "\t\t\t\tin",
        "\t\t\t\t    Tipos",
        "",
    ]
    return "\n".join(lineas)


def medidas_tmdl() -> str:
    lineas = ["table _Medidas", f"\tlineageTag: {guid('_Medidas')}", ""]
    for nombre, dax, formato, carpeta, categoria in medidas():
        lineas.append(f"\tmeasure {nombre_tmdl(nombre)} ={dax_tmdl(dax, chr(9) * 3)}")
        if formato:
            lineas.append(f"\t\tformatString: {formato}")
        if categoria:
            lineas.append(f"\t\tdataCategory: {categoria}")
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
    escribir(
        definicion / "expressions.tmdl",
        "\n".join(
            [
                f'expression RutaMarts = "{URL_DATOS}" meta '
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


def solido(valor: str) -> dict:
    return {"solid": {"color": valor}}


def tema() -> dict:
    colores_serie = [c for _, c in SEGMENTOS.values()] + list(GRUPOS_CREDITO.values())[:2]
    return {
        "name": "Coop Radar",
        "dataColors": colores_serie,
        "background": FONDO,
        "foreground": TEXTO,
        "tableAccent": ACENTO,
        "good": ESTADO["verde"],
        "neutral": ESTADO["amarillo"],
        "bad": ESTADO["rojo"],
        "maximum": RAMPA[1],
        "center": "#5d6773",
        "minimum": RAMPA[0],
        "textClasses": {
            "callout": {"fontSize": 24, "fontFace": "Segoe UI Semibold", "color": TEXTO},
            "title": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": TEXTO},
            "header": {"fontSize": 11, "fontFace": "Segoe UI Semibold", "color": TEXTO},
            "label": {"fontSize": 9, "fontFace": "Segoe UI", "color": TEXTO_SECUNDARIO},
        },
        "visualStyles": {
            "*": {
                "*": {
                    "background": [{"show": False}],
                    "border": [{"show": False}],
                    "dropShadow": [{"show": False}],
                    "title": [{"show": False}],
                    "visualHeader": [
                        {"foreground": solido(TEXTO_SECUNDARIO), "background": solido(PANEL)}
                    ],
                    "categoryAxis": [
                        {
                            "labelColor": solido(TEXTO_SECUNDARIO),
                            "gridlineShow": False,
                            "showAxisTitle": False,
                        }
                    ],
                    "valueAxis": [
                        {
                            "labelColor": solido(TEXTO_SECUNDARIO),
                            "gridlineColor": solido(BORDE_PANEL),
                            "showAxisTitle": False,
                        }
                    ],
                    "legend": [{"labelColor": solido(TEXTO_SECUNDARIO)}],
                }
            },
            "page": {
                "*": {
                    "background": [{"color": solido(FONDO), "transparency": 0}],
                    "outspace": [{"color": solido(FONDO)}],
                }
            },
            "slicer": {
                "*": {
                    "items": [{"fontColor": solido(TEXTO), "background": solido(PANEL)}],
                    "date": [{"fontColor": solido(TEXTO), "background": solido(PANEL)}],
                }
            },
            "tableEx": {
                "*": {
                    "grid": [
                        {
                            "gridHorizontal": False,
                            "gridVertical": False,
                            "outlineColor": solido(PANEL),
                        }
                    ],
                    "values": [
                        {"backColorPrimary": solido(PANEL), "backColorSecondary": solido(PANEL)}
                    ],
                }
            },
            "pivotTable": {
                "*": {
                    "grid": [{"outlineColor": solido(PANEL)}],
                    "columnHeaders": [
                        {"fontColor": solido(TEXTO_SECUNDARIO), "backColor": solido(PANEL)}
                    ],
                    "rowHeaders": [
                        {"fontColor": solido(TEXTO_SECUNDARIO), "backColor": solido(PANEL)}
                    ],
                }
            },
        },
    }


def fuente(tamano: int, negrita: bool = False) -> ImageFont.FreeTypeFont:
    familia = ["Segoe UI Semibold" if negrita else "Segoe UI", "DejaVu Sans"]
    ruta = font_manager.findfont(
        font_manager.FontProperties(family=familia), fallback_to_default=True
    )
    return ImageFont.truetype(ruta, tamano)


@dataclass
class Panel:
    rect: tuple[int, int, int, int]
    titulo: str = ""
    subtitulo: str = ""
    leyenda: tuple[tuple[str, str], ...] = ()


def dibujar_leyenda(dibujo: ImageDraw.ImageDraw, x: int, y: int, leyenda, derecha: bool) -> None:
    """Leyenda: punto de color y nombre, alineada a la izquierda o a la derecha de x."""
    letra = fuente(11)
    anchos = [dibujo.textlength(nombre, font=letra) for nombre, _ in leyenda]
    if derecha:
        x -= sum(anchos) + 26 * len(leyenda) - 12
    for (nombre, color_punto), ancho in zip(leyenda, anchos, strict=True):
        dibujo.ellipse([x, y - 4, x + 8, y + 4], fill=color_punto)
        dibujo.text((x + 14, y), nombre, font=letra, fill=TEXTO_SECUNDARIO, anchor="lm")
        x += ancho + 26


def fondo(pagina: dict) -> Image.Image:
    """Fondo de página: encabezado, cajas de filtros y paneles con su título."""
    ancho, alto = pagina.get("ancho", ANCHO), pagina.get("alto", ALTO)
    imagen = Image.new("RGB", (ancho, alto), FONDO)
    dibujo = ImageDraw.Draw(imagen)
    if pagina["titulo"]:
        dibujo.rounded_rectangle([MARGEN, 20, MARGEN + 4, 56], radius=2, fill=ACENTO)
        dibujo.text(
            (MARGEN + 16, 38), pagina["titulo"], font=fuente(24, True), fill=TEXTO, anchor="ls"
        )
        dibujo.text(
            (MARGEN + 16, 58),
            pagina["subtitulo"],
            font=fuente(12),
            fill=TEXTO_SECUNDARIO,
            anchor="ls",
        )
        dibujo.text(
            (ancho - MARGEN, alto - 8),
            "Coop Radar · datos públicos de la SEPS",
            font=fuente(10),
            fill=TEXTO_TENUE,
            anchor="rs",
        )
    if pagina.get("leyenda"):
        primer_filtro = min(x for _, (x, _, _, _) in pagina["filtros"])
        dibujar_leyenda(dibujo, primer_filtro - 24, 39, pagina["leyenda"], derecha=True)
    for etiqueta, (x, y, w, h) in pagina.get("filtros", []):
        dibujo.rounded_rectangle([x, y, x + w, y + h], radius=8, fill=PANEL, outline=BORDE_PANEL)
        dibujo.text(
            (x + 12, y + 13),
            etiqueta.upper(),
            font=fuente(9, True),
            fill=TEXTO_SECUNDARIO,
            anchor="ls",
        )
    for panel in pagina["paneles"]:
        x, y, w, h = panel.rect
        dibujo.rounded_rectangle([x, y, x + w, y + h], radius=10, fill=PANEL, outline=BORDE_PANEL)
        if panel.titulo:
            dibujo.text(
                (x + 18, y + 26), panel.titulo, font=fuente(15, True), fill=TEXTO, anchor="ls"
            )
        if panel.subtitulo:
            dibujo.text(
                (x + 18, y + 45),
                panel.subtitulo,
                font=fuente(11),
                fill=TEXTO_SECUNDARIO,
                anchor="ls",
            )
        if panel.leyenda and panel.subtitulo:
            dibujar_leyenda(dibujo, x + w - 18, y + 21, panel.leyenda, derecha=True)
        elif panel.leyenda:
            dibujar_leyenda(dibujo, x + 18, y + 41, panel.leyenda, derecha=False)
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


def literal(valor: str) -> dict:
    return {"expr": {"Literal": {"Value": valor}}}


def texto(valor: str) -> dict:
    return literal("'" + valor.replace("'", "''") + "'")


def color(valor: str) -> dict:
    return {"solid": {"color": texto(valor)}}


def por_medida(nombre: str, propiedades: dict) -> dict:
    return {"properties": propiedades, "selector": {"metadata": f"_Medidas.{nombre}"}}


def colores_por_valor(campo: dict, colores: dict[str, str]) -> list[dict]:
    """Color fijo para cada valor de una serie."""
    return [
        {
            "properties": {"fill": color(valor_color)},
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
        for valor, valor_color in colores.items()
    ]


def gradiente(nombre_medida: str, minimo: str, maximo: str) -> dict:
    return {
        "solid": {
            "color": {
                "expr": {
                    "FillRule": {
                        "Input": medida(nombre_medida)["field"],
                        "FillRule": {
                            "linearGradient2": {
                                "min": {"color": {"Literal": {"Value": f"'{minimo}'"}}},
                                "max": {"color": {"Literal": {"Value": f"'{maximo}'"}}},
                                "nullColoringStrategy": {
                                    "strategy": {"Literal": {"Value": "'noColor'"}}
                                },
                            }
                        },
                    }
                }
            }
        }
    }


def visual(
    nombre: str,
    tipo: str,
    posicion: tuple[int, int, int, int],
    roles: dict[str, list[dict]],
    objetos: dict | None = None,
    descendente_por: dict | None = None,
    tooltip_pagina: bool = False,
) -> dict:
    x, y, w, h = posicion
    # Sin título propio (está en el fondo) ni la barra de iconos que aparece al pasar el cursor.
    contenedor = {
        "title": [{"properties": {"show": literal("false")}}],
        "visualHeader": [{"properties": {"show": literal("false")}}],
    }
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
    if not roles:
        del configuracion["query"]  # el visual de imagen toma su medida de los objetos
    if objetos:
        configuracion["objects"] = objetos
    return {
        "$schema": f"{ESQUEMAS}/item/report/definition/visualContainer/2.0.0/schema.json",
        "name": nombre,
        "position": {"x": x, "y": y, "z": 0, "width": w, "height": h, "tabOrder": 0},
        "visual": configuracion,
    }


def filtro(
    nombre: str, caja: tuple[int, int, int, int], campo: dict, modo: str, unico: bool = False
) -> dict:
    """Filtro dentro de su caja del fondo, debajo de la etiqueta."""
    x, y, w, h = caja
    objetos = {
        "data": [{"properties": {"mode": texto(modo)}}],
        "header": [{"properties": {"show": literal("false")}}],
    }
    if unico:
        objetos["selection"] = [{"properties": {"singleSelect": literal("true")}}]
    return visual(nombre, "slicer", (x + 4, y - 2, w - 8, 34), {"Values": [campo]}, objetos=objetos)


def filtro_periodo(pagina: str) -> dict:
    return filtro(
        f"{pagina}_periodo",
        FILTRO_PERIODO,
        columna("dim_tiempo", "fecha_corte", "Periodo"),
        "Between",
    )


def filtro_segmento(pagina: str) -> dict:
    return filtro(
        f"{pagina}_segmento",
        FILTRO_SEGMENTO,
        columna("dim_segmento", "etiqueta", "Segmento"),
        "Dropdown",
    )


def imagen(
    nombre: str, posicion: tuple[int, int, int, int], nombre_medida: str, tamano: tuple[int, int]
) -> dict:
    """Medida SVG en un visual de imagen, con la medida como URL. tamano es el del SVG, igual al
    del visual, así que la imagen no se escala."""
    assert tamano == posicion[2:], (nombre, tamano, posicion)
    contenido = visual(
        nombre,
        "image",
        posicion,
        {},
        objetos={
            "image": [
                {
                    "properties": {
                        "sourceType": texto("imageUrl"),
                        "sourceUrl": {"expr": medida(nombre_medida)["field"]},
                    }
                }
            ]
        },
    )
    # Sin margen interno: el SVG ya trae el suyo y así no se reduce.
    contenido["visual"]["visualContainerObjects"]["padding"] = [
        {"properties": {lado: literal("0D") for lado in ("top", "bottom", "left", "right")}}
    ]
    return contenido


def lineas(
    nombre: str,
    posicion: tuple[int, int, int, int],
    series: list[tuple[str, str, str, int]],
    bandas: bool = False,
) -> dict:
    """Una línea por medida, cada una con su color y grosor (la leyenda está en el fondo).
    Con bandas, columnas grises sin separación marcan los periodos de estrés en un eje oculto."""
    proyecciones = [medida(m, etiqueta) for m, etiqueta, _, _ in series]
    objetos = {
        "dataPoint": [por_medida(m, {"fill": color(c)}) for m, _, c, _ in series],
        "lineStyles": [por_medida(m, {"strokeWidth": literal(f"{g}L")}) for m, _, _, g in series],
        "legend": [{"properties": {"show": literal("false")}}],
    }
    fecha = columna("dim_tiempo", "fecha_corte", "Mes")
    if bandas:
        objetos["dataPoint"] += [
            {"properties": {"defaultColor": color(BANDA)}},
            por_medida("Periodo de estrés", {"fill": color(BANDA)}),
        ]
        objetos["valueAxis"] = [
            {
                "properties": {
                    "show": literal("false"),
                    "secShow": literal("true"),
                    "start": literal("0D"),
                    "end": literal("1D"),
                }
            }
        ]
        objetos["categoryAxis"] = [{"properties": {"innerPadding": literal("0L")}}]
        return visual(
            nombre,
            "lineClusteredColumnComboChart",
            posicion,
            {
                "Category": [fecha],
                "Y": [medida("Periodo de estrés", "Periodo de estrés")],
                "Y2": proyecciones,
            },
            objetos=objetos,
            tooltip_pagina=True,
        )
    return visual(
        nombre,
        "lineChart",
        posicion,
        {"Category": [fecha], "Y": proyecciones},
        objetos=objetos,
        tooltip_pagina=True,
    )


def series_segmentos(indicador: str, con_sistema: bool = True) -> list[tuple[str, str, str, int]]:
    series = [
        (por_segmento(indicador, s), etiqueta, c, 2) for s, (etiqueta, c) in SEGMENTOS.items()
    ]
    if con_sistema:
        series.append((por_segmento(indicador, "Sistema"), "Sistema", TEXTO, 3))
    return series


LEYENDA_SEGMENTOS = tuple((e, c) for e, c in SEGMENTOS.values())
LEYENDA_CON_SISTEMA = (("Sistema", TEXTO), *LEYENDA_SEGMENTOS)


def matriz_calor(
    nombre: str,
    posicion,
    filas: dict,
    columnas_: dict | None,
    valores: list[str],
    mostrar_valores: bool,
) -> dict:
    """Matriz con fondo en degradado de un solo tono (más claro = valor más alto)."""
    reglas = []
    for nombre_medida in valores:
        propiedades = {"backColor": gradiente(nombre_medida, *RAMPA)}
        propiedades["fontColor"] = (
            gradiente(nombre_medida, TEXTO, FONDO)
            if mostrar_valores
            else gradiente(nombre_medida, *RAMPA)
        )
        reglas.append(
            {
                "properties": propiedades,
                "selector": {
                    "data": [{"dataViewWildcard": {"matchingOption": 1}}],
                    "metadata": f"_Medidas.{nombre_medida}",
                },
            }
        )
    roles = {"Rows": [filas], "Values": [medida(v, v.split(" · ")[-1]) for v in valores]}
    if columnas_:
        roles["Columns"] = [columnas_]
    return visual(
        nombre,
        "pivotTable",
        posicion,
        roles,
        objetos={
            "values": reglas,
            "subTotals": [
                {
                    "properties": {
                        "rowSubtotals": literal("false"),
                        "columnSubtotals": literal("false"),
                    }
                }
            ],
            "grid": [
                {
                    "properties": {
                        "gridVertical": literal("true"),
                        "gridVerticalColor": color(PANEL),
                        "gridVerticalWeight": literal("3D"),
                        "gridHorizontal": literal("true"),
                        "gridHorizontalColor": color(PANEL),
                        "gridHorizontalWeight": literal("3D"),
                        "outlineColor": color(PANEL),
                    }
                }
            ],
        },
    )


def barras(
    nombre: str, tipo: str, posicion, categoria: dict, valor: dict, ordenar: bool = False
) -> dict:
    """Barras de un solo color neutro con su valor; sin eje de valores."""
    return visual(
        nombre,
        tipo,
        posicion,
        {"Category": [categoria], "Y": [valor]},
        objetos={
            "dataPoint": [{"properties": {"fill": color(NEUTRO_BARRA)}}],
            "labels": [{"properties": {"show": literal("true"), "color": color(TEXTO_SECUNDARIO)}}],
            "valueAxis": [{"properties": {"show": literal("false")}}],
        },
        descendente_por=valor if ordenar else None,
        tooltip_pagina=False,
    )


def tarjetas(pagina: str, rects: list) -> list[dict]:
    return [
        imagen(f"{pagina}_tarjeta_{i}", recorte(r), kpi.nombre, tamano_svg(recorte(r)))
        for i, (kpi, r) in enumerate(zip(KPIS[pagina], rects, strict=True))
    ]


def paginas() -> list[dict]:
    """Páginas con sus visuales, sus filtros y los paneles del fondo (mismas posiciones)."""
    resultado = []

    resultado.append(
        {
            "nombre": "resumen",
            "titulo": "Resumen del sistema",
            "subtitulo": "Cooperativas de ahorro y crédito de los segmentos 1 a 3 y mutualistas. "
            "Tarjetas: último mes del periodo.",
            "filtros": [("Segmento", FILTRO_SEGMENTO), ("Periodo", FILTRO_PERIODO)],
            "paneles": [Panel(r) for r in TARJETAS_5]
            + [
                Panel(
                    R_MOROSIDAD,
                    "Morosidad del sistema y por segmento",
                    "Las franjas marcan la pandemia, el alza de morosidad y la crisis energética",
                    LEYENDA_CON_SISTEMA,
                ),
                Panel(
                    R_CALENDARIO,
                    "Morosidad por mes",
                    "Más claro, más morosidad. Cada diciembre baja por los castigos",
                ),
                Panel(
                    R_PENDIENTES, "2019 frente al último año completo", leyenda=LEYENDA_SEGMENTOS
                ),
                Panel(R_CONCENTRACION, "Concentración del activo"),
            ],
            "visuales": [filtro_segmento("resumen"), filtro_periodo("resumen")]
            + tarjetas("resumen", TARJETAS_5)
            + [
                lineas(
                    "resumen_morosidad",
                    interior(R_MOROSIDAD),
                    series_segmentos("Morosidad"),
                    bandas=True,
                ),
                imagen(
                    "resumen_calendario",
                    interior(R_CALENDARIO),
                    "Calendario de morosidad",
                    tamano_svg(interior(R_CALENDARIO)),
                ),
                imagen(
                    "resumen_pendientes",
                    interior(R_PENDIENTES),
                    "Pendientes 2019",
                    tamano_svg(interior(R_PENDIENTES)),
                ),
                imagen("resumen_hhi", HHI_TARJETA, "Tarjeta HHI", tamano_svg(HHI_TARJETA)),
                lineas("resumen_hhi_linea", HHI_LINEA, [("HHI del activo", "HHI", TEXTO, 2)]),
            ],
        }
    )

    titulos_segmento = {
        "Morosidad": "Morosidad",
        "Cobertura": "Cobertura de la cartera improductiva",
        "Solvencia": "Solvencia aproximada",
        "Liquidez": "Liquidez",
        "ROA": "ROA",
        "Eficiencia": "Eficiencia operativa (gasto / margen)",
    }
    resultado.append(
        {
            "nombre": "segmentos",
            "titulo": "Segmentos",
            "subtitulo": "Cada indicador por segmento y para el sistema, como razón de sumas.",
            "filtros": [("Periodo", FILTRO_PERIODO)],
            "leyenda": LEYENDA_CON_SISTEMA,
            "paneles": [
                Panel(r, titulos_segmento[i])
                for r, i in zip(R_SEGMENTOS, POR_SEGMENTO, strict=True)
            ],
            "visuales": [filtro_periodo("segmentos")]
            + [
                lineas(f"segmentos_{i.lower()}", interior(r, False), series_segmentos(i))
                for r, i in zip(R_SEGMENTOS, POR_SEGMENTO, strict=True)
            ],
        }
    )

    grupo = columna("dim_tipo_credito", "grupo", "Tipo de crédito")
    resultado.append(
        {
            "nombre": "credito",
            "titulo": "Crédito",
            "subtitulo": "Crédito nuevo (cartera 14) y composición de la cartera de las entidades.",
            "filtros": [("Segmento", FILTRO_SEGMENTO), ("Periodo", FILTRO_PERIODO)],
            "paneles": [Panel(r) for r in TARJETAS_4]
            + [
                Panel(
                    R_COMPOSICION,
                    "Composición del crédito concedido por año",
                    leyenda=tuple(GRUPOS_CREDITO.items()),
                ),
                Panel(R_MICRO, "Peso del microcrédito en la cartera", leyenda=LEYENDA_CON_SISTEMA),
                Panel(R_PROVINCIAS, "Monto concedido por provincia", "Periodo y segmento elegidos"),
            ],
            "visuales": [filtro_segmento("credito"), filtro_periodo("credito")]
            + tarjetas("credito", TARJETAS_4)
            + [
                visual(
                    "credito_composicion",
                    "hundredPercentStackedColumnChart",
                    interior(R_COMPOSICION),
                    {
                        "Category": [columna("dim_tiempo", "anio", "Año")],
                        "Y": [medida("Monto concedido")],
                        "Series": [grupo],
                    },
                    objetos={
                        "dataPoint": colores_por_valor(grupo, GRUPOS_CREDITO),
                        "legend": [{"properties": {"show": literal("false")}}],
                    },
                ),
                lineas(
                    "credito_microcredito",
                    interior(R_MICRO),
                    series_segmentos("Mezcla microcrédito"),
                ),
                barras(
                    "credito_provincias",
                    "clusteredBarChart",
                    interior(R_PROVINCIAS),
                    columna("dim_geografia", "provincia", "Provincia"),
                    medida("Monto concedido"),
                    ordenar=True,
                ),
            ],
        }
    )

    resultado.append(
        {
            "nombre": "riesgos",
            "titulo": "Riesgos",
            "subtitulo": "Alertas frente a los pares, puntaje analítico tipo CAMEL y sensibilidad.",
            "filtros": [("Periodo", FILTRO_PERIODO)],
            "paneles": [Panel(r) for r in TARJETAS_4]
            + [
                Panel(
                    R_ROJOS,
                    "Entidades con 3 o más indicadores en rojo",
                    leyenda=LEYENDA_CON_SISTEMA,
                ),
                Panel(
                    R_CAMEL,
                    "Entidades que empeoraron en 12 meses",
                    "Último mes · % de entidades de cada grupo de pares",
                ),
                Panel(
                    R_SENSIBILIDAD,
                    "Solvencia ante un alza de la morosidad",
                    "Último mes · la mora adicional se pierde · marca: percentil 10 histórico",
                ),
                Panel(
                    R_DISTRIBUCION,
                    "Distribución del puntaje CAMEL",
                    "Entidades en el último mes · 1 mejor, 5 peor",
                ),
            ],
            "visuales": [filtro_periodo("riesgos")]
            + tarjetas("riesgos", TARJETAS_4)
            + [
                lineas(
                    "riesgos_rojos",
                    interior(R_ROJOS),
                    series_segmentos("Entidades con 3 o más rojos"),
                ),
                matriz_calor(
                    "riesgos_camel",
                    interior(R_CAMEL),
                    columna("fct_alertas_riesgo", "grupo", "Grupo de pares"),
                    None,
                    [f"Empeoró · {nombre}" for _, nombre in DETERIORO],
                    mostrar_valores=True,
                ),
                imagen(
                    "riesgos_sensibilidad",
                    interior(R_SENSIBILIDAD),
                    "Sensibilidad por segmento",
                    tamano_svg(interior(R_SENSIBILIDAD)),
                ),
                barras(
                    "riesgos_distribucion",
                    "clusteredColumnChart",
                    interior(R_DISTRIBUCION),
                    columna("fct_puntaje_camel", "puntaje_redondeado", "Puntaje"),
                    medida("Entidades con puntaje CAMEL (último mes)", "Entidades"),
                ),
            ],
        }
    )

    leyenda_pares = (("Entidad", TEXTO), ("Grupo de pares", GRIS))
    resultado.append(
        {
            "nombre": "benchmarking",
            "titulo": "Benchmarking de entidad",
            "subtitulo": "Una cooperativa frente a su grupo de pares.",
            "filtros": [("Cooperativa", FILTRO_COOPERATIVA), ("Periodo", FILTRO_PERIODO)],
            "paneles": [
                Panel(R_FICHA),
                Panel(
                    R_POSICION,
                    "Posición frente a sus pares",
                    "Percentil de riesgo de cada indicador en el último mes reportado",
                ),
                Panel(R_MOROSIDAD_ENTIDAD, "Morosidad", leyenda=leyenda_pares),
                Panel(R_CAMEL_ENTIDAD, "Puntaje tipo CAMEL", leyenda=leyenda_pares),
            ],
            "visuales": [
                filtro(
                    "benchmarking_cooperativa",
                    FILTRO_COOPERATIVA,
                    columna("dim_entidad", "razon_social", "Cooperativa"),
                    "Dropdown",
                    unico=True,
                ),
                filtro_periodo("benchmarking"),
                imagen(
                    "benchmarking_ficha",
                    recorte(R_FICHA),
                    "Ficha de la entidad",
                    tamano_svg(recorte(R_FICHA)),
                ),
                imagen(
                    "benchmarking_posicion",
                    interior(R_POSICION),
                    "Posición frente a los pares",
                    tamano_svg(interior(R_POSICION)),
                ),
                lineas(
                    "benchmarking_morosidad",
                    interior(R_MOROSIDAD_ENTIDAD),
                    [
                        ("Morosidad", "Entidad", TEXTO, 3),
                        ("Morosidad del grupo de pares", "Grupo de pares", GRIS, 2),
                    ],
                ),
                lineas(
                    "benchmarking_camel",
                    interior(R_CAMEL_ENTIDAD),
                    [
                        ("Puntaje CAMEL", "Entidad", TEXTO, 3),
                        ("Puntaje CAMEL del grupo de pares", "Grupo de pares", GRIS, 2),
                    ],
                ),
            ],
        }
    )

    resultado.append(
        {
            "nombre": "tooltip",
            "titulo": "",
            "subtitulo": "",
            "tooltip": True,
            "paneles": [],
            "visuales": [imagen("tooltip_mes", (0, 0, *TOOLTIP), "Tooltip del mes", TOOLTIP)],
            "ancho": TOOLTIP[0],
            "alto": TOOLTIP[1],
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
    if DIR_FONDOS.exists():
        shutil.rmtree(DIR_FONDOS)
    DIR_FONDOS.mkdir(parents=True)
    recursos.mkdir(parents=True, exist_ok=True)
    for pagina in lista:
        ancho, alto = pagina.get("ancho", ANCHO), pagina.get("alto", ALTO)
        nombre_imagen = f"fondo_{pagina['nombre']}.png"
        lienzo = fondo(pagina)
        lienzo.save(DIR_FONDOS / nombre_imagen)
        lienzo.save(recursos / nombre_imagen)
        items.append({"name": nombre_imagen, "path": nombre_imagen, "type": "Image"})
        datos_pagina = {
            "$schema": f"{ESQUEMAS}/item/report/definition/page/2.0.0/schema.json",
            "name": pagina["nombre"],
            "displayName": pagina["titulo"] or "Tooltip",
            "displayOption": "FitToPage",
            "height": alto,
            "width": ancho,
            "objects": fondo_pagina(nombre_imagen),
        }
        if pagina.get("tooltip"):
            datos_pagina["type"] = "Tooltip"
            datos_pagina["visibility"] = "HiddenInViewMode"
            datos_pagina["pageBinding"] = {"name": guid("tooltip"), "type": "Tooltip"}
        carpeta = definicion / "pages" / pagina["nombre"]
        escribir(carpeta / "page.json", datos_pagina)
        # Los filtros van encima del resto de los visuales.
        visuales = sorted(pagina["visuales"], key=lambda v: v["visual"]["visualType"] == "slicer")
        for orden, contenido in enumerate(visuales):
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
