from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest


RAIZ = Path(__file__).resolve().parents[1]
GUION = RAIZ / "herramientas" / "preparar_vm_oracle.sh"
BASH = shutil.which("bash")


@pytest.mark.skipif(BASH is None, reason="bash no está instalado")
def test_el_guion_tiene_sintaxis_bash_valida() -> None:
    resultado = subprocess.run(
        [BASH, "-n", str(GUION)], capture_output=True, text=True, encoding="utf-8"
    )

    assert resultado.returncode == 0, resultado.stderr


@pytest.mark.skipif(BASH is None, reason="bash no está instalado")
def test_la_ayuda_no_necesita_una_vm_ni_hace_cambios() -> None:
    resultado = subprocess.run(
        [BASH, str(GUION), "--ayuda"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )

    assert resultado.returncode == 0, resultado.stderr
    assert "--solo-verificar" in resultado.stdout
    assert "nunca pide, copia ni imprime secretos" in resultado.stdout


@pytest.mark.skipif(BASH is None, reason="bash no está instalado")
def test_un_agente_desconocido_se_rechaza_antes_de_tocar_el_sistema() -> None:
    resultado = subprocess.run(
        [BASH, str(GUION), "--agente", "inventado", "--solo-base"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )

    assert resultado.returncode != 0
    assert "Agente desconocido" in resultado.stderr


def test_no_ejecuta_instaladores_descargados_ni_npm_como_root() -> None:
    contenido = GUION.read_text(encoding="utf-8")

    assert "| bash" not in contenido
    assert "| sh" not in contenido
    assert "sudo npm" not in contenido


def test_el_aprovisionador_indica_el_siguiente_paso() -> None:
    creador = (RAIZ / "herramientas" / "crear_vm_oracle.ps1").read_text(
        encoding="utf-8"
    )

    assert "preparar_vm_oracle.sh" in creador
    assert "--solo-base" in creador
