"""Detección y descarga de las bases anuales publicadas en el portal estadístico de la SEPS."""

import hashlib
import logging
import re
import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from typing import NamedTuple
from urllib.parse import unquote, urlparse

import duckdb
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from coopradar import manifiesto

log = logging.getLogger(__name__)

# Título del panel de cada base dentro de la sección "Bases de Datos" del portal.
BASES = {
    "estados_financieros": "Estados Financieros Mensuales",
    "volumen_credito": "Volumen de crédito mensual",
}


class Enlace(NamedTuple):
    periodo: str
    url: str


class Metadatos(NamedTuple):
    url: str
    nombre: str
    bytes_: int
    etag: str | None
    ultima_modificacion: datetime | None


def crear_sesion(user_agent: str) -> requests.Session:
    reintentos = Retry(
        total=5,
        backoff_factor=2,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET", "HEAD"),
    )
    sesion = requests.Session()
    sesion.headers["User-Agent"] = user_agent
    sesion.mount("https://", HTTPAdapter(max_retries=reintentos))
    sesion.mount("http://", HTTPAdapter(max_retries=reintentos))
    return sesion


def periodo_desde_texto(texto: str) -> str:
    texto = texto.strip()
    if re.fullmatch(r"\d{4}", texto):
        return texto
    if "anterior" in texto.lower():
        return "anteriores"
    raise ValueError(f"Etiqueta de periodo desconocida en el portal: {texto!r}")


def listar_enlaces(html: str, titulo_panel: str) -> list[Enlace]:
    """Enlaces de descarga de una base, uno por año, sin el bloque de segmentos 4 y 5."""
    soup = BeautifulSoup(html, "html.parser")
    # Cada pestaña temática del portal tiene su propio bloque "Bases de Datos".
    secciones = [
        bloque
        for bloque in soup.select("div.vc_toggle")
        if (titulo := bloque.select_one(".vc_toggle_title"))
        and titulo.get_text(strip=True).startswith("Bases de Datos")
    ]
    if not secciones:
        raise ValueError("El portal no tiene la sección 'Bases de Datos'")
    panel = next(
        (
            encontrado
            for seccion in secciones
            if (
                encontrado := seccion.find(
                    "div", class_="panel-collapse", attrs={"aria-labelledby": titulo_panel}
                )
            )
        ),
        None,
    )
    if panel is None:
        raise ValueError(f"El portal no tiene el panel {titulo_panel!r} en 'Bases de Datos'")

    enlaces = []
    for a in panel.find_all("a", href=re.compile("process_download")):
        etiquetas = (li.find(string=True, recursive=False) or "" for li in a.find_parents("li"))
        if any("4 y 5" in etiqueta for etiqueta in etiquetas):
            continue
        enlaces.append(Enlace(periodo_desde_texto(a.get_text()), a["href"]))

    periodos = [e.periodo for e in enlaces]
    if not enlaces or len(set(periodos)) != len(periodos):
        raise ValueError(f"Enlaces inesperados en el panel {titulo_panel!r}: {periodos}")
    return enlaces


def consultar_metadatos(sesion: requests.Session, url: str) -> Metadatos:
    respuesta = sesion.head(url, allow_redirects=True, timeout=60)
    respuesta.raise_for_status()
    fecha = respuesta.headers.get("Last-Modified")
    ultima = parsedate_to_datetime(fecha).astimezone(UTC).replace(tzinfo=None) if fecha else None
    return Metadatos(
        url=respuesta.url,
        nombre=unquote(Path(urlparse(respuesta.url).path).name),
        bytes_=int(respuesta.headers["Content-Length"]),
        etag=respuesta.headers.get("ETag"),
        ultima_modificacion=ultima,
    )


def hay_cambios(registro: dict | None, meta: Metadatos, destino: Path) -> bool:
    if registro is None or not destino.exists():
        return True
    anterior = (
        registro["nombre_archivo"],
        registro["bytes"],
        registro["etag"],
        registro["ultima_modificacion"],
    )
    return anterior != (meta.nombre, meta.bytes_, meta.etag, meta.ultima_modificacion)


def descargar(sesion: requests.Session, meta: Metadatos, destino: Path) -> str:
    """Descarga a un archivo parcial, verifica el tamaño y devuelve el SHA-256."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_name(destino.name + ".parcial")
    sha = hashlib.sha256()
    escritos = 0
    with sesion.get(meta.url, stream=True, timeout=(30, 300)) as respuesta:
        respuesta.raise_for_status()
        with parcial.open("wb") as archivo:
            for bloque in respuesta.iter_content(chunk_size=1 << 20):
                archivo.write(bloque)
                sha.update(bloque)
                escritos += len(bloque)
    if escritos != meta.bytes_:
        parcial.unlink()
        raise OSError(f"{meta.nombre}: se recibieron {escritos} bytes de {meta.bytes_}")
    parcial.replace(destino)
    return sha.hexdigest()


def extraer(
    con: duckdb.DuckDBPyConnection,
    sesion: requests.Session,
    dir_raw: Path,
    url_portal: str,
    pausa: float,
) -> int:
    """Descarga los archivos nuevos o modificados y los registra en el manifiesto."""
    manifiesto.crear(con)
    pagina = sesion.get(url_portal, timeout=60)
    pagina.raise_for_status()
    descargados = 0
    for base, titulo in BASES.items():
        for enlace in listar_enlaces(pagina.text, titulo):
            time.sleep(pausa)
            meta = consultar_metadatos(sesion, enlace.url)
            registro = manifiesto.buscar(con, base, enlace.periodo)
            destino = dir_raw / base / meta.nombre
            if not hay_cambios(registro, meta, destino):
                log.info("%s %s sin cambios (%s)", base, enlace.periodo, meta.nombre)
                continue
            if registro and registro["nombre_archivo"] != meta.nombre:
                (dir_raw / base / registro["nombre_archivo"]).unlink(missing_ok=True)
            log.info(
                "Descargando %s %s: %s (%d bytes)", base, enlace.periodo, meta.nombre, meta.bytes_
            )
            time.sleep(pausa)
            sha256 = descargar(sesion, meta, destino)
            manifiesto.registrar_descarga(
                con,
                base=base,
                periodo=enlace.periodo,
                nombre_archivo=meta.nombre,
                url=meta.url,
                sha256=sha256,
                bytes_=meta.bytes_,
                etag=meta.etag,
                ultima_modificacion=meta.ultima_modificacion,
            )
            descargados += 1
    log.info("Archivos descargados: %d", descargados)
    return descargados
