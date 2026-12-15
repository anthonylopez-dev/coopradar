"""Línea de comandos: python -m coopradar <comando>."""

import argparse

from coopradar import __version__


def construir_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="coopradar",
        description=(
            "Pipeline de indicadores financieros y de riesgo de las cooperativas de ahorro "
            "y crédito del Ecuador, con datos públicos de la SEPS."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = construir_parser()
    parser.parse_args(argv)
    # Los comandos (extraer, cargar, exportar, todo) se añaden en la fase 3.
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
