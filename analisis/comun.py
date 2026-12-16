"""Lectura de marts, paleta, estilo y gráficos compartidos por los análisis y el informe, y
resultados de cada análisis para que el informe los cite."""

import calendar
import json
from collections.abc import Callable
from datetime import date

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import polars as pl
from matplotlib import font_manager

from coopradar import config

DIR_MARTS = config.DIR_DATOS / "marts"
# Cifras clave de cada análisis (no se versionan); el informe las lee en vez de recalcularlas.
DIR_RESULTADOS = config.DIR_DATOS / "resultados"

# Paleta validada (dataviz, todos los pares, superficie blanca): esmeralda, azul y naranja para
# los segmentos 1, 2 y 3, en el mismo orden que el dashboard; gris neutro para las mutualistas,
# que se rotulan siempre. aplicar_modo la cambia por su versión para fondo oscuro.
COLOR_SEGMENTO = {
    "SEGMENTO 1": "#00876c",
    "SEGMENTO 2": "#257de0",
    "SEGMENTO 3": "#d65a1f",
    "SEGMENTO 1 MUTUALISTA": "#8a8a8a",
}
ETIQUETA_SEGMENTO = {
    "SEGMENTO 1": "Segmento 1",
    "SEGMENTO 2": "Segmento 2",
    "SEGMENTO 3": "Segmento 3",
    "SEGMENTO 1 MUTUALISTA": "Mutualistas",
}
COLOR_TEXTO = "#191919"
COLOR_TEXTO_SECUNDARIO = "#666666"
COLOR_EVENTO = "#efefef"


def leer(tabla: str) -> pl.DataFrame:
    """Lee un mart exportado por `python -m coopradar exportar`."""
    ruta = DIR_MARTS / f"{tabla}.parquet"
    if not ruta.exists():
        raise FileNotFoundError(f"{ruta} no existe: ejecuta `python -m coopradar todo`")
    # Los saldos vienen como DECIMAL(18,2); en Float64 las razones no se truncan a dos decimales.
    return pl.read_parquet(ruta).with_columns(pl.col(pl.Decimal).cast(pl.Float64))


def escanear(tabla: str) -> pl.LazyFrame:
    """Lectura perezosa de un mart grande (fct_saldos_mensuales), para filtrar antes de cargar."""
    return pl.scan_parquet(DIR_MARTS / f"{tabla}.parquet").with_columns(
        pl.col(pl.Decimal).cast(pl.Float64)
    )


MESES = [
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]


def sumar_meses(fecha: date, n: int) -> date:
    """Último día del mes que está n meses después de fecha (n negativo: antes)."""
    anio, mes = divmod(fecha.year * 12 + fecha.month - 1 + n, 12)
    return date(anio, mes + 1, calendar.monthrange(anio, mes + 1)[1])


def razon(datos: pl.DataFrame, indicador: str, desde: date, hasta: date) -> float:
    """Razón de sumas de un indicador entre dos fechas de corte (inclusive)."""
    tramo = datos.filter(pl.col("fecha_corte").is_between(desde, hasta))
    return tramo[f"{indicador}_numerador"].sum() / tramo[f"{indicador}_denominador"].sum()


def mes_anio(fecha: date) -> str:
    return f"{MESES[fecha.month - 1]} de {fecha.year}"


def num(valor: float, decimales: int = 1) -> str:
    """Número con coma decimal y espacio de miles, como se escribe en el informe."""
    if round(valor, decimales) == 0:
        valor = 0.0  # evita "-0"
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", " ").replace(".", ",")


def pct(valor: float, decimales: int = 1) -> str:
    """Una razón (0,0791) como porcentaje con coma decimal (7,9 %), para texto Markdown.

    El espacio es `&nbsp;` para que la cifra y el signo no queden en líneas distintas; Quarto
    escribiría el carácter U+00A0 como `\\xa0` literal.
    """
    return f"{num(valor * 100, decimales)}&nbsp;%"


def tabla(datos: pl.DataFrame, decimales: int = 1):
    """DataFrame como tabla Markdown, con los números en formato del informe."""
    from IPython.display import Markdown

    def celda(valor: object) -> str:
        if valor is None:
            return "–"
        if isinstance(valor, float):
            return num(valor, decimales)
        return str(valor)

    filas = [
        "| " + " | ".join(datos.columns) + " |",
        "|" + "|".join("---" for _ in datos.columns) + "|",
    ]
    filas += ["| " + " | ".join(celda(v) for v in fila) + " |" for fila in datos.iter_rows()]
    return Markdown("\n".join(filas))


# Geist, la misma familia del informe; si los archivos no están, quedan las alternativas.
DIR_FUENTES = config.RAIZ / "informe" / "fuentes"


# Colores de cada modo del informe. En el oscuro, los segmentos toman los tonos del dashboard,
# más vivos, y el fondo es el mismo tinta.
MODOS = {
    "claro": {
        "fondo": "#ffffff",
        "texto": "#191919",
        "secundario": "#666666",
        "borde": "#c2c2c2",
        "cuadricula": "#e7e7e7",
        "evento": "#efefef",
        "segmento": {
            "SEGMENTO 1": "#00876c",
            "SEGMENTO 2": "#257de0",
            "SEGMENTO 3": "#d65a1f",
            "SEGMENTO 1 MUTUALISTA": "#8a8a8a",
        },
    },
    "oscuro": {
        "fondo": "#0e1217",
        "texto": "#e6e9ed",
        "secundario": "#98a2ad",
        "borde": "#39414c",
        "cuadricula": "#1f262e",
        "evento": "#19202a",
        "segmento": {
            "SEGMENTO 1": "#00a888",
            "SEGMENTO 2": "#338ced",
            "SEGMENTO 3": "#e76624",
            "SEGMENTO 1 MUTUALISTA": "#7d8794",
        },
    },
}


def aplicar_estilo() -> None:
    for archivo in sorted(DIR_FUENTES.glob("*.ttf")):
        font_manager.fontManager.addfont(str(archivo))
    mpl.rcParams.update(
        {
            "figure.figsize": (9, 4.2),
            "figure.dpi": 110,
            "font.family": ["Geist", "Segoe UI", "DejaVu Sans", "sans-serif"],
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.grid.axis": "y",
            "axes.axisbelow": True,
            "grid.linewidth": 0.8,
            "lines.linewidth": 2,
            "legend.frameon": False,
        }
    )
    aplicar_modo("claro")


def aplicar_modo(modo: str) -> None:
    """Cambia la paleta de los gráficos y del estilo de matplotlib a la del modo dado."""
    global COLOR_TEXTO, COLOR_TEXTO_SECUNDARIO, COLOR_EVENTO
    colores = MODOS[modo]
    # Se modifican en el lugar: los análisis importan estos diccionarios por nombre.
    COLOR_SEGMENTO.update(colores["segmento"])
    COLOR_GRUPO_CREDITO.update(
        {grupo: COLOR_SEGMENTO[segmento] for grupo, segmento in SEGMENTO_GRUPO_CREDITO.items()}
    )
    COLOR_TEXTO = colores["texto"]
    COLOR_TEXTO_SECUNDARIO = colores["secundario"]
    COLOR_EVENTO = colores["evento"]
    mpl.rcParams.update(
        {
            "figure.facecolor": colores["fondo"],
            "axes.facecolor": colores["fondo"],
            "savefig.facecolor": colores["fondo"],
            "text.color": colores["texto"],
            "axes.labelcolor": colores["secundario"],
            "axes.edgecolor": colores["borde"],
            "grid.color": colores["cuadricula"],
            "xtick.color": colores["secundario"],
            "ytick.color": colores["secundario"],
        }
    )


def en_dos_modos(dibujar: Callable[[], object]) -> None:
    """Dibuja y muestra el gráfico en modo claro y luego en oscuro.

    Va con `#| renderings: [light, dark]` en la celda: Quarto muestra la versión del modo activo
    del informe y, en el PDF, solo la clara. Al terminar deja el modo claro.
    """
    for modo in ("claro", "oscuro"):
        aplicar_modo(modo)
        dibujar()
        # Los bordes de las barras apiladas toman el color del fondo de cada modo.
        for eje in plt.gcf().axes:
            for barra in eje.patches:
                barra.set_edgecolor(MODOS[modo]["fondo"])
        plt.show()
    aplicar_modo("claro")


def sombrear_eventos(ax: plt.Axes, eventos: pl.DataFrame, rotular: bool = True) -> None:
    """Sombrea los periodos de estrés; los rótulos alternan dos alturas para no pisarse."""
    for i, fila in enumerate(eventos.iter_rows(named=True)):
        ax.axvspan(fila["desde"], fila["hasta"], color=COLOR_EVENTO, zorder=0, lw=0)
        if rotular:
            ax.text(
                fila["desde"],
                1.02 + 0.08 * (i % 2),
                fila["etiqueta"],
                transform=ax.get_xaxis_transform(),
                va="bottom",
                fontsize=8,
                color=COLOR_TEXTO_SECUNDARIO,
            )


def eventos() -> pl.DataFrame:
    """Primer y último mes de cada evento, desde dim_tiempo."""
    etiquetas = {
        "pandemia": "Pandemia",
        "alza_morosidad": "Alza de morosidad",
        "crisis_energetica": "Crisis energética",
    }
    return (
        leer("dim_tiempo")
        .filter(pl.col("evento").is_not_null())
        .group_by("evento")
        .agg(desde=pl.col("fecha_corte").min(), hasta=pl.col("fecha_corte").max())
        .with_columns(etiqueta=pl.col("evento").replace_strict(etiquetas))
        .sort("desde")
    )


def rotular_finales(ax: plt.Axes, finales: list[tuple[float, str, object]]) -> None:
    """Nombres al final de cada línea, separados al menos un 5 % del alto del eje."""
    abajo, arriba = ax.get_ylim()
    separacion = (arriba - abajo) * 0.05
    previo = None
    for y, texto, x in sorted(finales, key=lambda f: f[0]):
        if previo is not None and y < previo + separacion:
            y = previo + separacion
        previo = y
        ax.annotate(
            texto,
            (x, y),
            xytext=(6, 0),
            textcoords="offset points",
            va="center",
            fontsize=9,
            color=COLOR_TEXTO,
            annotation_clip=False,
        )


def lineas_por_segmento(
    ax: plt.Axes, datos: pl.DataFrame, columna: str, porcentaje: bool = True
) -> None:
    """Una línea por segmento con su nombre al final (sin leyenda aparte)."""
    finales = []
    for segmento, color in COLOR_SEGMENTO.items():
        serie = datos.filter(pl.col("segmento") == segmento).sort("fecha_corte").drop_nulls(columna)
        if serie.is_empty():
            continue
        valores = serie[columna] * (100 if porcentaje else 1)
        ax.plot(serie["fecha_corte"], valores, color=color, lw=2)
        finales.append((valores[-1], ETIQUETA_SEGMENTO[segmento], serie["fecha_corte"][-1]))
    if porcentaje:
        formato_porcentaje(ax)
    rotular_finales(ax, finales)


def formato_porcentaje(ax: plt.Axes, eje: str = "y") -> None:
    """Marcas en % con coma decimal; un decimal si el rango del eje es menor a 5 puntos."""
    abajo, arriba = ax.get_ylim() if eje == "y" else ax.get_xlim()
    decimales = 1 if arriba - abajo < 5 else 0
    formato = mpl.ticker.FuncFormatter(lambda v, _: f"{num(v, decimales)} %")
    (ax.yaxis if eje == "y" else ax.xaxis).set_major_formatter(formato)


def ultimo_anio_completo() -> int:
    """Último año con diciembre publicado, es decir, con sus 12 meses."""
    return int(leer("dim_tiempo").filter(pl.col("mes") == 12)["anio"].max())


def _a_json(valor: object) -> object:
    if isinstance(valor, np.generic):
        return valor.item()
    if isinstance(valor, date):
        return valor.isoformat()
    raise TypeError(f"{type(valor).__name__} no se puede guardar como resultado")


def guardar_resultados(nombre: str, valores: dict) -> None:
    """Guarda las cifras clave de un análisis para que el informe las cite."""
    DIR_RESULTADOS.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(valores, default=_a_json, ensure_ascii=False, indent=1)
    (DIR_RESULTADOS / f"{nombre}.json").write_text(texto, encoding="utf-8")


def leer_resultados(nombre: str) -> dict:
    ruta = DIR_RESULTADOS / f"{nombre}.json"
    if not ruta.exists():
        raise FileNotFoundError(f"{ruta} no existe: ejecuta `quarto render analisis` antes")
    return json.loads(ruta.read_text(encoding="utf-8"))


def figura_series_segmento(
    segmentos: pl.DataFrame, indicadores: dict[str, str], alto_fila: float = 3.1
) -> plt.Figure:
    """Una fila por indicador, una línea por segmento y los periodos de estrés sombreados."""
    periodos = eventos()
    fig, ejes = plt.subplots(
        len(indicadores), 1, figsize=(9, alto_fila * len(indicadores)), sharex=True
    )
    for n, (eje, (indicador, nombre)) in enumerate(zip(ejes, indicadores.items(), strict=True)):
        sombrear_eventos(eje, periodos, rotular=n == 0)
        lineas_por_segmento(eje, segmentos, indicador)
        eje.set_title(nombre, loc="left", fontsize=11, pad=28 if n == 0 else 8)
    fig.tight_layout()
    return fig


def figura_concentracion(sistema: pl.DataFrame) -> plt.Figure:
    """HHI sobre activo y participación de las 5 y 10 mayores del sistema."""
    fig, (izq, der) = plt.subplots(1, 2, figsize=(10, 3.8))
    izq.plot(sistema["fecha_corte"], sistema["hhi_activo"], color=COLOR_SEGMENTO["SEGMENTO 1"])
    izq.set_title("HHI sobre activo", loc="left")
    finales = []
    for columna, color, nombre in [
        ("participacion_top5_activo", COLOR_SEGMENTO["SEGMENTO 1"], "5 mayores"),
        ("participacion_top10_activo", COLOR_SEGMENTO["SEGMENTO 2"], "10 mayores"),
    ]:
        der.plot(sistema["fecha_corte"], sistema[columna] * 100, color=color)
        finales.append((sistema[columna][-1] * 100, nombre, sistema["fecha_corte"][-1]))
    formato_porcentaje(der)
    rotular_finales(der, finales)
    der.set_title("Participación en el activo", loc="left")
    fig.tight_layout()
    return fig


GRUPOS_CREDITO = {"consumo": "Consumo", "microcredito": "Microcrédito"}
# Cada grupo toma el color de un segmento: verde, naranja y azul, como antes del cambio de paleta.
SEGMENTO_GRUPO_CREDITO = {
    "Consumo": "SEGMENTO 1",
    "Microcrédito": "SEGMENTO 3",
    "Otros": "SEGMENTO 2",
}
COLOR_GRUPO_CREDITO = {
    grupo: COLOR_SEGMENTO[segmento] for grupo, segmento in SEGMENTO_GRUPO_CREDITO.items()
}


def composicion_credito(desde: int, hasta: int) -> pl.DataFrame:
    """Participación de consumo, microcrédito y otros en el monto concedido por año. Solo crédito
    nuevo: cartera 14 (originales y novadas), sin diferimientos ni reprogramaciones."""
    return (
        leer("fct_volumen_credito")
        .filter(pl.col("tipo_operacion").str.starts_with("CARTERA DE CREDITOS"))
        .join(leer("dim_tipo_credito"), on="tipo_credito")
        .with_columns(
            anio=pl.col("fecha_corte").dt.year(),
            grupo=pl.col("categoria").replace_strict(GRUPOS_CREDITO, default="Otros"),
        )
        .filter(pl.col("anio").is_between(desde, hasta))
        .group_by("anio", "grupo")
        .agg(pl.col("monto_concedido").sum())
        .with_columns(
            participacion=pl.col("monto_concedido") / pl.col("monto_concedido").sum().over("anio")
        )
        .sort("anio", "grupo")
    )


def figura_composicion(composicion: pl.DataFrame) -> plt.Figure:
    """Barras apiladas de la composición del crédito concedido por año."""
    anios = sorted(composicion["anio"].unique().to_list())
    fig, ax = plt.subplots(figsize=(9, 4))
    base = np.zeros(len(anios))
    for grupo, color in COLOR_GRUPO_CREDITO.items():
        por_anio = dict(
            composicion.filter(pl.col("grupo") == grupo).select("anio", "participacion").iter_rows()
        )
        valores = np.array([por_anio.get(a, 0.0) * 100 for a in anios])
        ax.bar(
            anios,
            valores,
            bottom=base,
            color=color,
            edgecolor="white",
            linewidth=2,
            width=0.7,
            label=grupo,
        )
        base += valores
    ax.set_ylim(0, 100)
    formato_porcentaje(ax)
    ax.set_xticks(anios)
    ax.legend(ncols=3, loc="upper left", bbox_to_anchor=(0, 1.12))
    return fig
