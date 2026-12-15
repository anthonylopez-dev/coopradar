"""Publicación de resultados: marts al release datos-latest, JSON web a la rama main, e informe y
dbt docs a GitHub Pages (rama gh-pages)."""

import logging
import shutil
import subprocess
from pathlib import Path

log = logging.getLogger(__name__)

RELEASE = "datos-latest"
RAMA = "main"
RAMA_PAGINAS = "gh-pages"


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


def verificar_rama(raiz: Path) -> None:
    """Se publica solo desde main, para no difundir trabajo que no se ha integrado."""
    rama = _ejecutar(raiz, "git", "branch", "--show-current").stdout.strip()
    if rama != RAMA:
        raise RuntimeError(f"La publicación corre en la rama {RAMA}; la rama actual es {rama}")


def armar_sitio(destino: Path, informe_html: Path, informe_pdf: Path, dbt_html: Path) -> None:
    """Sitio de GitHub Pages: el informe en la raíz, su PDF al lado y los dbt docs en dbt/."""
    for origen in (informe_html, informe_pdf, dbt_html):
        if not origen.exists():
            raise FileNotFoundError(f"Falta {origen}")
    (destino / "dbt").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(informe_html, destino / "index.html")
    shutil.copyfile(informe_pdf, destino / "informe.pdf")
    shutil.copyfile(dbt_html, destino / "dbt" / "index.html")
    # Sin Jekyll, GitHub Pages sirve los archivos tal cual.
    (destino / ".nojekyll").write_text("")


def publicar_sitio(raiz: Path, sitio: Path) -> None:
    """Reemplaza la rama gh-pages con un solo commit que contiene el sitio. Sin historial, las
    versiones anteriores del HTML (varios MB cada una) no se acumulan en el repositorio."""
    verificar_rama(raiz)
    remoto = _ejecutar(raiz, "git", "remote", "get-url", "origin").stdout.strip()
    autor = [
        f"user.{clave}={_ejecutar(raiz, 'git', 'config', f'user.{clave}').stdout.strip()}"
        for clave in ("name", "email")
    ]
    _ejecutar(sitio, "git", "init", "-b", RAMA_PAGINAS)
    _ejecutar(sitio, "git", "add", ".")
    _ejecutar(
        sitio,
        "git",
        "-c",
        autor[0],
        "-c",
        autor[1],
        "commit",
        "-m",
        "docs: publicar informe y documentacion de dbt",
    )
    _ejecutar(sitio, "git", "push", "--force", remoto, f"{RAMA_PAGINAS}:{RAMA_PAGINAS}")
    log.info("Informe y dbt docs publicados en la rama %s", RAMA_PAGINAS)


def publicar(raiz: Path, dir_marts: Path, dir_web: Path) -> None:
    """Sube los Parquet al release y versiona exports/web en main.

    Solo actúa en la rama main y sin otros cambios sin confirmar, para no mezclar la publicación
    con trabajo en curso del repositorio.
    """
    carpeta_web = dir_web.relative_to(raiz).as_posix()
    verificar_rama(raiz)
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
