import io
import zipfile
from pathlib import Path

import duckdb
import pytest

from coopradar import manifiesto
from coopradar.carga import cargar, normalizar_columna, sha256_de

# Formato de 2015 a 2021: `;`, BOM, sin comillas, decimal con punto.
FORMATO_ANTIGUO = (
    "﻿FECHA_DE_CORTE;SEGMENTO;RUC;RAZON_SOCIAL;CUENTA;DESCRIPCION_CUENTA;SALDO_USD\r\n"
    "2015-9-30;SEGMENTO 3;0190160459001;COOPERATIVA UNO;1;ACTIVO;8147036.62\r\n"
    "2015-9-30;SEGMENTO 3;0190160459001;COOPERATIVA UNO;11;FONDOS DISPONIBLES;890244.19\r\n"
)
# Formato de 2022 en adelante: tabulación, comillas, decimal con coma, saldo vacío.
FORMATO_NUEVO = (
    "FECHA DE CORTE\tSEGMENTO\tRUC\tRAZON SOCIAL\tCUENTA\tDESCRIPCION CUENTA\tSALDO (USD)\r\n"
    '"2026-4-30"\t"SEGMENTO 1"\t"0190021769001"\t"COOPERATIVA DOS, LTDA."\t"1"\t"ACTIVO"'
    "\t57447484,02\r\n"
    '"2026-4-30"\t"SEGMENTO 1"\t"0190021769001"\t"COOPERATIVA DOS, LTDA."\t"110515"'
    '\t"TRANSFERENCIAS EN TRÁNSITO"\t\r\n'
)


def _zip(ruta: Path, archivos: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as zip_:
        for nombre, contenido in archivos.items():
            zip_.writestr(nombre, contenido)
    return ruta


def _anidado(archivos: dict[str, bytes]) -> bytes:
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w") as zip_:
        for nombre, contenido in archivos.items():
            zip_.writestr(nombre, contenido)
    return memoria.getvalue()


def _registrar(con: duckdb.DuckDBPyConnection, ruta: Path, periodo: str) -> None:
    manifiesto.crear(con)
    manifiesto.registrar_descarga(
        con,
        base="estados_financieros",
        periodo=periodo,
        nombre_archivo=ruta.name,
        url=f"https://ejemplo/{ruta.name}",
        sha256=sha256_de(ruta),
        bytes_=ruta.stat().st_size,
        etag=None,
        ultima_modificacion=None,
    )


@pytest.fixture
def dir_raw(tmp_path: Path) -> Path:
    carpeta = tmp_path / "raw" / "estados_financieros"
    carpeta.mkdir(parents=True)
    return tmp_path / "raw"


def _filas(con: duckdb.DuckDBPyConnection) -> list[tuple]:
    return con.execute(
        "select * exclude (_cargado_en) from raw.estados_financieros order by all"
    ).fetchall()


def test_normalizar_columna() -> None:
    assert normalizar_columna("SALDO (USD)") == "saldo_usd"
    assert normalizar_columna("﻿FECHA_DE_CORTE") == "fecha_de_corte"
    assert normalizar_columna("TIPO DE CRÉDITO") == "tipo_de_credito"


def test_carga_ambos_formatos_sin_transformar_valores(dir_raw: Path) -> None:
    con = duckdb.connect()
    carpeta = dir_raw / "estados_financieros"
    antiguo = _zip(carpeta / "2018-EEFF-MEN.zip", {"2018.csv": FORMATO_ANTIGUO.encode()})
    nuevo = _zip(carpeta / "2026_EEFF-Men.zip", {"2026_EEFF-Men.txt": FORMATO_NUEVO.encode()})
    _registrar(con, antiguo, "2018")
    _registrar(con, nuevo, "2026")

    assert cargar(con, dir_raw) == 4

    filas = con.execute(
        "select fecha_de_corte, ruc, razon_social, cuenta, saldo_usd, _archivo "
        "from raw.estados_financieros order by fecha_de_corte, cuenta"
    ).fetchall()
    assert filas == [
        ("2015-9-30", "0190160459001", "COOPERATIVA UNO", "1", "8147036.62", "2018.csv"),
        ("2015-9-30", "0190160459001", "COOPERATIVA UNO", "11", "890244.19", "2018.csv"),
        (
            "2026-4-30",
            "0190021769001",
            "COOPERATIVA DOS, LTDA.",
            "1",
            "57447484,02",
            "2026_EEFF-Men.txt",
        ),
        (
            "2026-4-30",
            "0190021769001",
            "COOPERATIVA DOS, LTDA.",
            "110515",
            None,
            "2026_EEFF-Men.txt",
        ),
    ]
    estados = con.execute(
        f"select periodo, estado, filas_cargadas from {manifiesto.TABLA} order by periodo"
    ).fetchall()
    assert estados == [("2018", "cargado", 2), ("2026", "cargado", 2)]


def test_cargar_dos_veces_produce_las_mismas_filas(dir_raw: Path) -> None:
    con = duckdb.connect()
    ruta = _zip(
        dir_raw / "estados_financieros" / "2026_EEFF-Men.zip",
        {"2026_EEFF-Men.txt": FORMATO_NUEVO.encode()},
    )
    _registrar(con, ruta, "2026")
    cargar(con, dir_raw)
    primera = _filas(con)

    _registrar(con, ruta, "2026")  # el mismo archivo vuelve a quedar pendiente
    cargar(con, dir_raw)
    assert _filas(con) == primera
    assert cargar(con, dir_raw) == 0  # sin pendientes no hace nada


def test_version_nueva_reemplaza_a_la_anterior(dir_raw: Path) -> None:
    con = duckdb.connect()
    carpeta = dir_raw / "estados_financieros"
    _registrar(con, _zip(carpeta / "v1.zip", {"a.csv": FORMATO_ANTIGUO.encode()}), "2018")
    cargar(con, dir_raw)
    una_fila = FORMATO_ANTIGUO.rsplit("\r\n", 2)[0] + "\r\n"
    _registrar(con, _zip(carpeta / "v2.zip", {"a.csv": una_fila.encode()}), "2018")
    cargar(con, dir_raw)
    assert con.execute("select count(*) from raw.estados_financieros").fetchone()[0] == 1


def test_zip_anidado_de_anios_anteriores(dir_raw: Path) -> None:
    con = duckdb.connect()
    ruta = _zip(
        dir_raw / "estados_financieros" / "Anos-anteriores_EEFF-Men.zip",
        {
            "2015 EEFF MEN.zip": _anidado({"2015.csv": FORMATO_ANTIGUO.encode()}),
            "2016 EEFF MEN.zip": _anidado({"2016.csv": FORMATO_ANTIGUO.encode()}),
        },
    )
    _registrar(con, ruta, "anteriores")
    assert cargar(con, dir_raw) == 4
    archivos = con.execute(
        "select distinct _archivo from raw.estados_financieros order by 1"
    ).fetchall()
    assert archivos == [("2015.csv",), ("2016.csv",)]


def test_columnas_inesperadas_detienen_la_carga_y_marcan_error(dir_raw: Path) -> None:
    con = duckdb.connect()
    malo = FORMATO_ANTIGUO.replace("SALDO_USD", "SALDO_EUR")
    ruta = _zip(dir_raw / "estados_financieros" / "malo.zip", {"malo.csv": malo.encode()})
    _registrar(con, ruta, "2018")
    with pytest.raises(ValueError, match="saldo_eur"):
        cargar(con, dir_raw)
    assert manifiesto.buscar(con, "estados_financieros", "2018")["estado"] == "error"
    assert con.execute("select count(*) from raw.estados_financieros").fetchone()[0] == 0


def test_archivos_manuales_se_registran_y_cargan(dir_raw: Path) -> None:
    con = duckdb.connect()
    manual = dir_raw / "estados_financieros" / "manual"
    manual.mkdir()
    (manual / "2026_EEFF-Men.txt").write_bytes(FORMATO_NUEVO.encode())
    assert cargar(con, dir_raw) == 2
    registro = manifiesto.buscar(con, "estados_financieros", "manual/2026_EEFF-Men.txt")
    assert registro["estado"] == "cargado"
    assert cargar(con, dir_raw) == 0


# Volumen de crédito: 2015 a 2020 con `;`, sin espacios en los encabezados y la fecha primero;
# 2025 y 2026 con tabulación, comillas, `CODIG DPA` y fecha con hora.
VC_ANTIGUO = (
    "﻿FECHADECORTE;SEGMENTO;ESTADOOPERACION;TIPOOPERACION;TIPOCREDITOGENERAL;TIPODECRÉDITO;"
    "DESTINOFINANCIERO;CODIGOACTIVIDADECONOMICA;ACTIVIDADECONOMICASECCION;"
    "ACTIVIDADECONOMICADIVISION;ACTIVIDADECONOMICAGRUPO;ACTIVIDADECONOMICACLASE;"
    "ACTIVIDADECONOMICASUBCLASE;ACTIVIDADECONOMICA;PROVINCIA;CODIGODPA;CANTON;PARROQUIA;"
    "TIPOPERSONA;SEXO;INSTRUCCION;RANGOEDAD;RANGOMONTOCREDITOCONCEDIDO;"
    "RANGOPLAZOORIGINALCONCESION;NRO.SUJETOSCREDITO;NRO.OPERACIONES;MONTOCONCEDIDO_USD\r\n"
    "28/02/2015;SEGMENTO 3;Original;CARTERA DE CREDITOS(cuenta 14, excepto tarjetas de crédito);"
    "Microcrédito;Microcrédito;Capital de Trabajo;-99;NO DEFINIDO; ; ; ; ; ;PICHINCHA;1701;"
    "QUITO; ;NATURAL;HOMBRE;BASICA;Entre 18 a 29;Hasta mil dólares;Negativo;1;1;1000\r\n"
)
VC_NUEVO = (
    "\t".join(
        [
            "TIPO OPERACION",
            "ESTADO OPERACION",
            "SEGMENTO",
            "CODIGO ACTIVIDAD ECONOMICA",
            "ACTIVIDAD ECONOMICA SECCION",
            "ACTIVIDAD ECONOMICA DIVISION",
            "ACTIVIDAD ECONOMICA GRUPO",
            "ACTIVIDAD ECONOMICA CLASE",
            "ACTIVIDAD ECONOMICA SUBCLASE",
            "ACTIVIDAD ECONOMICA",
            "CANTON",
            "CODIG DPA",
            "PARROQUIA",
            "PROVINCIA",
            "FECHA DE CORTE",
            "TIPO CREDITO GENERAL",
            "INSTRUCCION",
            "SEXO",
            "DESTINO FINANCIERO",
            "RANGO EDAD",
            "RANGO MONTO CREDITO CONCEDIDO",
            "RANGO PLAZO ORIGINAL CONCESION",
            "TIPO PERSONA",
            "TIPO DE CRÉDITO",
            "NRO. SUJETOS CREDITO",
            "NRO. OPERACIONES",
            "MONTO CONCEDIDO (USD)",
        ]
    )
    + "\r\n"
    + '"CARTERA DE CREDITOS(cuenta 14, excepto tarjetas de crédito)"\t"Original"\t"SEGMENTO 1"'
    '\t"N000000"\t"CONSUMO - NO PRODUCTIVO"\t""\t""\t""\t""\t""\t"QUITO"\t"170118"'
    '\t"LA ECUATORIANA"\t"PICHINCHA"\t2026-01-31 00:00:00,000\t"Consumo"\t"BACHILLERATO"'
    '\t"HOMBRE"\t"No productivas"\t"Entre 18 a 29"\t"Mayor a 1 hasta 5 mil dólares"'
    '\t"Entre 13 a 72 meses"\t"NATURAL"\t"Consumo"\t1\t1\t5000,5\r\n'
)


def test_volumen_de_credito_con_encabezados_distintos(tmp_path: Path) -> None:
    con = duckdb.connect()
    carpeta = tmp_path / "raw" / "volumen_credito"
    carpeta.mkdir(parents=True)
    antiguo = _zip(carpeta / "2015.zip", {"2015 Volumen Men.csv": VC_ANTIGUO.encode()})
    nuevo = _zip(carpeta / "2026.zip", {"2026-VOL-MEN.txt": VC_NUEVO.encode()})
    manifiesto.crear(con)
    for ruta, periodo in ((antiguo, "anteriores"), (nuevo, "2026")):
        manifiesto.registrar_descarga(
            con,
            base="volumen_credito",
            periodo=periodo,
            nombre_archivo=ruta.name,
            url=f"https://ejemplo/{ruta.name}",
            sha256=sha256_de(ruta),
            bytes_=ruta.stat().st_size,
            etag=None,
            ultima_modificacion=None,
        )

    assert cargar(con, tmp_path / "raw") == 2

    filas = con.execute(
        "select fecha_de_corte, codigo_dpa, canton, tipo_de_credito, monto_concedido_usd "
        "from raw.volumen_credito order by codigo_dpa"
    ).fetchall()
    assert filas == [
        ("28/02/2015", "1701", "QUITO", "Microcrédito", "1000"),
        ("2026-01-31 00:00:00,000", "170118", "QUITO", "Consumo", "5000,5"),
    ]


def test_columna_canonica() -> None:
    from coopradar.carga import columna_canonica

    assert columna_canonica("volumen_credito", "FECHADECORTE") == "fecha_de_corte"
    assert columna_canonica("volumen_credito", "CODIG DPA") == "codigo_dpa"
    assert columna_canonica("volumen_credito", "MONTOCONCEDIDO_USD") == "monto_concedido_usd"
    assert columna_canonica("estados_financieros", "SALDO (USD)") == "saldo_usd"
    assert columna_canonica("estados_financieros", "OTRA COLUMNA") == "otra_columna"
