import subprocess
from pathlib import Path

import pytest

from coopradar.publicacion import armar_sitio, cambios_ajenos, publicar, publicar_sitio


def test_cambios_ajenos() -> None:
    estado = (
        " M exports/web/metadatos.json\n?? exports/web/nuevo.json\n M src/coopradar/config.py\n"
    )
    assert cambios_ajenos(estado, "exports/web") == ["src/coopradar/config.py"]
    assert cambios_ajenos(" M exports/web/a.json\n", "exports/web") == []
    assert cambios_ajenos("", "exports/web") == []


def _repo(tmp_path: Path, rama: str) -> Path:
    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-b", rama)
    git("config", "user.email", "prueba@example.com")
    git("config", "user.name", "Prueba")
    (tmp_path / "exports" / "web").mkdir(parents=True)
    (tmp_path / "exports" / "web" / "metadatos.json").write_text("{}\n")
    (tmp_path / "README.md").write_text("x\n")
    git("add", ".")
    git("commit", "-m", "inicio")
    return tmp_path


def test_publicar_solo_en_main(tmp_path: Path) -> None:
    raiz = _repo(tmp_path, "fase-x")
    with pytest.raises(RuntimeError, match="rama main"):
        publicar(raiz, raiz / "data" / "marts", raiz / "exports" / "web")


def test_publicar_no_mezcla_trabajo_en_curso(tmp_path: Path) -> None:
    raiz = _repo(tmp_path, "main")
    (raiz / "README.md").write_text("cambio en curso\n")
    with pytest.raises(RuntimeError, match="README.md"):
        publicar(raiz, raiz / "data" / "marts", raiz / "exports" / "web")


def test_publicar_sitio_reemplaza_gh_pages(tmp_path: Path) -> None:
    remoto = tmp_path / "remoto.git"
    subprocess.run(["git", "init", "--bare", str(remoto)], check=True, capture_output=True)
    (tmp_path / "repo").mkdir()
    raiz = _repo(tmp_path / "repo", "main")
    subprocess.run(["git", "remote", "add", "origin", str(remoto)], cwd=raiz, check=True)
    fuentes = tmp_path / "fuentes"
    fuentes.mkdir()
    for nombre in ("informe.html", "informe.pdf", "static_index.html"):
        (fuentes / nombre).write_text(nombre)

    for version in (1, 2):
        sitio = tmp_path / f"sitio{version}"
        sitio.mkdir()
        armar_sitio(
            sitio,
            fuentes / "informe.html",
            fuentes / "informe.pdf",
            fuentes / "static_index.html",
        )
        publicar_sitio(raiz, sitio)

    def git_remoto(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=remoto, check=True, capture_output=True, text=True
        ).stdout

    archivos = git_remoto("ls-tree", "-r", "--name-only", "gh-pages").split()
    assert sorted(archivos) == [".nojekyll", "dbt/index.html", "index.html", "informe.pdf"]
    # Cada publicación reemplaza la rama: un solo commit, sin historial.
    assert git_remoto("rev-list", "--count", "gh-pages").strip() == "1"
    assert git_remoto("show", "gh-pages:dbt/index.html") == "static_index.html"


def test_armar_sitio_falla_sin_informe(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="informe.html"):
        armar_sitio(
            tmp_path / "sitio",
            tmp_path / "informe.html",
            tmp_path / "informe.pdf",
            tmp_path / "static_index.html",
        )
