import subprocess
import sys


def test_ayuda_de_la_cli() -> None:
    resultado = subprocess.run(
        [sys.executable, "-m", "coopradar", "--help"], capture_output=True, text=True
    )
    assert resultado.returncode == 0
    assert "usage: coopradar" in resultado.stdout
