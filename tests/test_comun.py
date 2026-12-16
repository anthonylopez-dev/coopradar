import sys

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import pytest  # noqa: E402

from coopradar import config  # noqa: E402

sys.path.insert(0, str(config.RAIZ / "analisis"))
import comun  # noqa: E402


@pytest.fixture(autouse=True)
def modo_claro():
    comun.aplicar_estilo()
    yield
    comun.aplicar_estilo()
    plt.close("all")


def test_pct_no_separa_cifra_y_signo() -> None:
    assert comun.pct(0.0791) == "7,9&nbsp;%"
    assert comun.pct(0.00412, 2) == "0,41&nbsp;%"


def test_aplicar_modo_cambia_paleta_y_estilo() -> None:
    claro = dict(comun.COLOR_SEGMENTO)
    comun.aplicar_modo("oscuro")
    assert comun.COLOR_SEGMENTO == comun.MODOS["oscuro"]["segmento"]
    assert comun.COLOR_TEXTO == comun.MODOS["oscuro"]["texto"]
    assert plt.rcParams["axes.facecolor"] == comun.MODOS["oscuro"]["fondo"]
    assert comun.COLOR_GRUPO_CREDITO["Microcrédito"] == comun.COLOR_SEGMENTO["SEGMENTO 3"]
    comun.aplicar_modo("claro")
    assert comun.COLOR_SEGMENTO == claro


def test_en_dos_modos_dibuja_cada_modo_y_vuelve_al_claro(monkeypatch) -> None:
    fondos = []
    monkeypatch.setattr(
        plt, "show", lambda: fondos.append(plt.gcf().axes[0].patches[0].get_edgecolor())
    )

    def dibujar() -> None:
        _, eje = plt.subplots()
        eje.bar([0], [1], edgecolor="white")

    comun.en_dos_modos(dibujar)
    oscuro = matplotlib.colors.to_rgba(comun.MODOS["oscuro"]["fondo"])
    assert fondos == [(1.0, 1.0, 1.0, 1.0), oscuro]
    assert comun.COLOR_TEXTO == comun.MODOS["claro"]["texto"]
