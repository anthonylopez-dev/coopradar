"""Publicación de resultados: marts al release datos-latest y JSON web a la rama main."""

import logging
import subprocess
from pathlib import Path

log = logging.getLogger(__name__)

RELEASE = "datos-latest"
RAMA = "main"


def cambios_ajenos(estado_porcelain: str, carpeta_permitida: str) -> list[str]:
    """Rutas con cambios sin confirmar que no están dentro de carpeta_permitida."""
    rutas = [
        linea[3:].strip().strip('"') for linea in estado_porcelain.splitlines() if linea.strip()
    ]
    return [r for r in rutas if not r.startswith(carpeta_permitida.rstrip("/") + "/")]


def _ejecutar(raiz: Path, *comando: str) -> subprocess.CompletedProcess:
    resultado = subprocess.run(comando, cwd=raiz, capture_output=True, text=True)
    if resultado.returncode != 0:
        raise RuntimeError(f"{' '.join(comando[:3])} falló: {resultado.stderr.strip()}")
    return resultado


def publicar(raiz: Path, dir_marts: Path, dir_web: Path) -> None:
    """Sube los Parquet al release y versiona exports/web en main.

    Solo actúa en la rama main y sin otros cambios sin confirmar, para no mezclar la publicación
    con trabajo en curso del repositorio.
    """
    carpeta_web = dir_web.relative_to(raiz).as_posix()
    rama = _ejecutar(raiz, "git", "branch", "--show-current").stdout.strip()
    if rama != RAMA:
        raise RuntimeError(f"La publicación corre en la rama {RAMA}; la rama actual es {rama}")
    ajenos = cambios_ajenos(_ejecutar(raiz, "git", "status", "--porcelain").stdout, carpeta_web)
    if ajenos:
        raise RuntimeError(f"Hay cambios sin confirmar fuera de {carpeta_web}: {ajenos}")

    parquets = sorted(dir_marts.glob("*.parquet"))
    if not parquets:
        raise RuntimeError(f"No hay Parquet en {dir_marts}: ejecuta exportar antes de publicar")
    existe = subprocess.run(
        ["gh", "release", "view", RELEASE], cwd=raiz, capture_output=True, text=True
    )
    if existe.returncode != 0:
        _ejecutar(
            raiz,
            "gh",
            "release",
            "create",
            RELEASE,
            "--title",
            "Datos más recientes",
            "--notes",
            "Marts en Parquet generados por el pipeline mensual",
        )
    _ejecutar(raiz, "gh", "release", "upload", RELEASE, *map(str, parquets), "--clobber")
    log.info("Subidos %d Parquet al release %s", len(parquets), RELEASE)

    _ejecutar(raiz, "git", "add", carpeta_web)
    sin_cambios = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=raiz).returncode == 0
    if sin_cambios:
        log.info("Sin cambios en %s", carpeta_web)
        return
    _ejecutar(raiz, "git", "commit", "-m", "datos: actualizar exportaciones web")
    _ejecutar(raiz, "git", "pull", "--rebase", "origin", RAMA)
    _ejecutar(raiz, "git", "push", "origin", RAMA)
    log.info("Exportaciones web versionadas en %s", RAMA)
