"""Lectura de marts, paleta y estilo de gráficos compartidos por los análisis."""

import calendar
from datetime import date
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import polars as pl

from coopradar import config

DIR_MARTS = config.DIR_DATOS / "marts"

# Paleta validada (dataviz, todos los pares, superficie blanca): esmeralda, naranja y azul para
# los segmentos 1, 2 y 3; gris neutro para las mutualistas, que se rotulan siempre.
COLOR_SEGMENTO = {
    "SEGMENTO 1": "#00876c",
    "SEGMENTO 2": "#d65a1f",
    "SEGMENTO 3": "#257de0",
    "SEGMENTO 1 MUTUALISTA": "#8a8a8a",
}
ETIQUETA_SEGMENTO = {
    "SEGMENTO 1": "Segmento 1",
    "SEGMENTO 2": "Segmento 2",
    "SEGMENTO 3": "Segmento 3",
    "SEGMENTO 1 MUTUALISTA": "Mutualistas",
}
COLOR_SISTEMA = "#00876c"
COLOR_TEXTO = "#191919"
COLOR_TEXTO_SECUNDARIO = "#666666"
COLOR_EVENTO = "#efefef"
# Estados del semáforo (paleta de estado fija; siempre con etiqueta).
COLOR_SEMAFORO = {"verde": "#0aac23", "amarillo": "#fbb315", "rojo": "#dc3c3d"}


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
    """Una razón (0,0791) como porcentaje con coma decimal (7,9 %)."""
    return f"{num(valor * 100, decimales)} %"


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


def aplicar_estilo() -> None:
    mpl.rcParams.update(
        {
            "figure.figsize": (9, 4.2),
            "figure.dpi": 110,
            "font.family": ["Segoe UI", "DejaVu Sans", "sans-serif"],
            "font.size": 10,
            "text.color": COLOR_TEXTO,
            "axes.labelcolor": COLOR_TEXTO_SECUNDARIO,
            "axes.edgecolor": "#c2c2c2",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.grid.axis": "y",
            "grid.color": "#e7e7e7",
            "grid.linewidth": 0.8,
            "xtick.color": COLOR_TEXTO_SECUNDARIO,
            "ytick.color": COLOR_TEXTO_SECUNDARIO,
            "lines.linewidth": 2,
            "legend.frameon": False,
        }
    )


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


def ruta_relativa(ruta: Path) -> str:
    return ruta.relative_to(config.RAIZ).as_posix()
