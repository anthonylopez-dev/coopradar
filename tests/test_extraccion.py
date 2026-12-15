from datetime import datetime
from pathlib import Path

import duckdb
import pytest

from coopradar import manifiesto
from coopradar.extraccion import (
    Metadatos,
    descargar,
    hay_cambios,
    listar_enlaces,
    periodo_desde_texto,
)

FIXTURE = Path(__file__).parent / "fixtures" / "portal_estadisticas.html"
META = Metadatos(
    url="https://estadisticas.seps.gob.ec/wp-content/uploads/2026/11/2026_EEFF-Men.zip",
    nombre="2026_EEFF-Men.zip",
    bytes_=22403995,
    etag='"155db9b-6606ae286bdc6"',
    ultima_modificacion=datetime(2026, 11, 16, 20, 47, 23),
)


def test_lista_solo_la_base_mensual_de_segmentos_1_a_3() -> None:
    enlaces = listar_enlaces(FIXTURE.read_text(encoding="utf-8"), "Estados Financieros Mensuales")
    assert [e.periodo for e in enlaces] == ["2026", "2025", "2024", "2018", "anteriores"]
    ids = [e.url.rsplit("=", 1)[1] for e in enlaces]
    # Ni el reporte de "Resumen Reportes" (3255) ni la base de segmentos 4 y 5 (3560).
    assert ids == ["3258", "2773", "2330", "898", "899"]


def test_falla_si_el_panel_no_existe() -> None:
    with pytest.raises(ValueError, match="Tarjetas"):
        listar_enlaces(FIXTURE.read_text(encoding="utf-8"), "Tarjetas de crédito mensual")


def test_periodo_desde_texto() -> None:
    assert periodo_desde_texto(" 2021 ") == "2021"
    assert periodo_desde_texto("Años Anteriores") == "anteriores"
    with pytest.raises(ValueError):
        periodo_desde_texto("Enero")


def _registrar(con: duckdb.DuckDBPyConnection, meta: Metadatos) -> dict:
    manifiesto.crear(con)
    manifiesto.registrar_descarga(
        con,
        base="estados_financieros",
        periodo="2026",
        nombre_archivo=meta.nombre,
        url=meta.url,
        sha256="abc",
        bytes_=meta.bytes_,
        etag=meta.etag,
        ultima_modificacion=meta.ultima_modificacion,
    )
    return manifiesto.buscar(con, "estados_financieros", "2026")


def test_deteccion_de_archivos_nuevos_contra_el_manifiesto(tmp_path: Path) -> None:
    destino = tmp_path / META.nombre
    destino.write_bytes(b"zip")
    con = duckdb.connect()
    manifiesto.crear(con)

    assert hay_cambios(manifiesto.buscar(con, "estados_financieros", "2026"), META, destino)

    registro = _registrar(con, META)
    assert not hay_cambios(registro, META, destino)
    assert hay_cambios(registro, META._replace(etag='"otro"'), destino)
    assert hay_cambios(registro, META._replace(bytes_=1), destino)
    assert hay_cambios(registro, META._replace(nombre="2026_EEFF-Men-v2.zip"), destino)
    destino.unlink()
    assert hay_cambios(registro, META, destino)


class _RespuestaFalsa:
    def __init__(self, contenido: bytes) -> None:
        self.contenido = contenido

    def __enter__(self) -> "_RespuestaFalsa":
        return self

    def __exit__(self, *args: object) -> None:
        pass

    def raise_for_status(self) -> None:
        pass

    def iter_content(self, chunk_size: int) -> list[bytes]:
        return [self.contenido]


class _SesionFalsa:
    def __init__(self, contenido: bytes) -> None:
        self.contenido = contenido

    def get(self, url: str, **kwargs: object) -> _RespuestaFalsa:
        return _RespuestaFalsa(self.contenido)


def test_descarga_incompleta_no_deja_archivo(tmp_path: Path) -> None:
    destino = tmp_path / "base" / META.nombre
    with pytest.raises(OSError, match="bytes"):
        descargar(_SesionFalsa(b"corto"), META, destino)
    assert not destino.exists()
    assert list(destino.parent.iterdir()) == []


def test_descarga_completa_devuelve_sha256(tmp_path: Path) -> None:
    destino = tmp_path / META.nombre
    sha = descargar(_SesionFalsa(b"abc"), META._replace(bytes_=3), destino)
    assert destino.read_bytes() == b"abc"
    assert sha == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_busca_el_panel_en_todos_los_bloques_de_bases_de_datos() -> None:
    enlaces = listar_enlaces(FIXTURE.read_text(encoding="utf-8"), "Volumen de crédito mensual")
    assert [(e.periodo, e.url.rsplit("=", 1)[1]) for e in enlaces] == [
        ("2026", "3277"),
        ("anteriores", "1085"),
    ]
