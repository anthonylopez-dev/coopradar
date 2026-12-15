"""Formato uniforme de logging para todos los comandos."""

import logging
from pathlib import Path

FORMATO = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def configurar_log(nivel: int = logging.INFO, archivo: Path | None = None) -> None:
    """Log en consola y, si se indica, también en un archivo (las tareas programadas no
    muestran la consola)."""
    manejadores: list[logging.Handler] = [logging.StreamHandler()]
    if archivo is not None:
        archivo.parent.mkdir(parents=True, exist_ok=True)
        manejadores.append(logging.FileHandler(archivo, encoding="utf-8"))
    logging.basicConfig(
        level=nivel, format=FORMATO, datefmt="%Y-%m-%d %H:%M:%S", handlers=manejadores
    )
