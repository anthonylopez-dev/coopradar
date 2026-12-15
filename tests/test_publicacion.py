import subprocess
from pathlib import Path

import pytest

from coopradar.publicacion import cambios_ajenos, publicar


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
