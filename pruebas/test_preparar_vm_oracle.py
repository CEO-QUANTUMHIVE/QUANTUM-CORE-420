from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest


RAIZ = Path(__file__).resolve().parents[1]
GUION = RAIZ / "herramientas" / "preparar_vm_oracle.sh"
RUTA_GIT = shutil.which("git")
BASH_DE_GIT = (
    Path(RUTA_GIT).resolve().parent.parent / "bin" / "bash.exe"
    if RUTA_GIT
    else None
)
BASH = str(BASH_DE_GIT) if BASH_DE_GIT and BASH_DE_GIT.is_file() else shutil.which("bash")
ENTORNO_BASH = os.environ.copy()
if BASH_DE_GIT and BASH_DE_GIT.is_file():
    utilidades_git = BASH_DE_GIT.parent.parent / "usr" / "bin"
    ENTORNO_BASH["PATH"] = f"{utilidades_git}{os.pathsep}{ENTORNO_BASH['PATH']}"


@pytest.mark.skipif(BASH is None, reason="bash no está instalado")
def test_el_guion_tiene_sintaxis_bash_valida() -> None:
    resultado = subprocess.run(
        [BASH, "-n", str(GUION)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=ENTORNO_BASH,
    )

    assert resultado.returncode == 0, resultado.stderr


@pytest.mark.skipif(BASH is None, reason="bash no está instalado")
def test_la_ayuda_no_necesita_una_vm_ni_hace_cambios() -> None:
    resultado = subprocess.run(
        [BASH, str(GUION), "--ayuda"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=ENTORNO_BASH,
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
        env=ENTORNO_BASH,
    )

    assert resultado.returncode != 0
    assert "Agente desconocido" in resultado.stderr


def test_no_ejecuta_instaladores_descargados_ni_npm_como_root() -> None:
    contenido = GUION.read_text(encoding="utf-8")

    assert "| bash" not in contenido
    assert "| sh" not in contenido
    assert "sudo npm" not in contenido


def test_reusa_node_moderno_y_no_instala_npm_con_apt() -> None:
    contenido = GUION.read_text(encoding="utf-8")

    assert 'command -v node' in contenido
    assert '((VERSION_NODE >= 18))' in contenido
    assert "apt-get install -y nodejs npm" not in contenido
    assert "apt-get install -y nodejs" in contenido


def test_el_aprovisionador_indica_el_siguiente_paso() -> None:
    creador = (RAIZ / "herramientas" / "crear_vm_oracle.ps1").read_text(
        encoding="utf-8"
    )

    assert "preparar_vm_oracle.sh" in creador
    assert "--solo-base" in creador
