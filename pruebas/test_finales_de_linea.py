"""Un guion de shell tiene que salir del repositorio en LF, siempre.

El 27/08 se delegó `herramientas/preparar_vm_oracle.sh`, se probó en Windows
-cinco pruebas en verde-, se copió a la VM de Oracle y murió así:

    /tmp/preparar_vm_oracle.sh: line 7: $'\r': command not found
    /tmp/preparar_vm_oracle.sh: line 8: set: pipefail: invalid option name

El guion estaba perfecto. El blob del commit estaba en LF limpio. Lo rompía
`core.autocrlf=true` al sacarlo en Windows: el archivo llegaba a Linux con un
retorno de carro al final de cada línea, y bash lo leía como parte del
comando. El error no nombra la codificación ni el final de línea: dice que no
encuentra un comando llamado `\r`.

Es la trampa del cuaderno de nuevo -«un fallo tapado se ve igual que un
sistema sano»-, con un agravante: las pruebas pasaban porque corrían en la
misma máquina que introducía el defecto. `bash -n` en Git Bash tolera el CRLF.
Sólo se ve cuando el archivo cruza a la máquina de destino.

`.gitattributes` es la cura. Esta prueba es lo que impide que se borre.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]


def _guiones() -> list[Path]:
    """Los `.sh` que git tiene versionados, no los que haya sueltos."""
    salida = subprocess.run(
        ["git", "ls-files", "*.sh"],
        cwd=RAIZ, capture_output=True, text=True, encoding="utf-8",
    )
    return [RAIZ / linea for linea in salida.stdout.split("\n") if linea.strip()]


def test_hay_guiones_de_shell_versionados() -> None:
    """Si no hay ninguno, las pruebas de abajo pasarían sin comprobar nada."""
    assert _guiones(), "no se encontró ningún .sh: las pruebas siguientes serían vacías"


@pytest.mark.parametrize("guion", _guiones(), ids=lambda p: p.name)
def test_git_saca_el_guion_en_lf(guion: Path) -> None:
    """`git check-attr` es quien decide, no lo que uno lea en un archivo."""
    salida = subprocess.run(
        ["git", "check-attr", "eol", "--", str(guion.relative_to(RAIZ)).replace("\\", "/")],
        cwd=RAIZ, capture_output=True, text=True, encoding="utf-8",
    )

    assert salida.stdout.strip().endswith(": lf"), (
        f"{guion.name} no está declarado como LF: «{salida.stdout.strip()}». "
        "Con core.autocrlf=true sale en CRLF y muere en la VM."
    )


@pytest.mark.parametrize("guion", _guiones(), ids=lambda p: p.name)
def test_el_guion_no_tiene_retornos_de_carro_en_el_disco(guion: Path) -> None:
    """La comprobación de verdad: lo que se copiaría a la VM tal cual está."""
    crudo = guion.read_bytes()

    assert b"\r\n" not in crudo, (
        f"{guion.name} tiene CRLF en el árbol de trabajo. Copiado a Linux, "
        "bash falla en la primera línea con «$'\\r': command not found»."
    )
