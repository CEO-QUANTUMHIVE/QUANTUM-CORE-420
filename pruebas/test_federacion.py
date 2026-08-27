"""La federación se descubre sola: no hay archivo de configuración.

Cada repositorio clonado en la carpeta de la federación declara su origen en
`git remote`, y la base guarda ese mismo identificador en `repositorios`. Con
esas dos puntas alcanza para saber qué carpeta es qué departamento, sin que
nadie mantenga una lista a mano —que es justo lo que se desincroniza—.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from herramientas.federacion import (
    Modulo,
    descubrir_modulos,
    identificador_de_remoto,
)


# ── Leer el origen ────────────────────────────────────────────────────────

@pytest.mark.parametrize("remoto", [
    "https://github.com/CEO-QUANTUMHIVE/FABRICA-DE-AGENTES.git",
    "https://github.com/CEO-QUANTUMHIVE/FABRICA-DE-AGENTES",
    "git@github.com:CEO-QUANTUMHIVE/FABRICA-DE-AGENTES.git",
    "ssh://git@github.com/CEO-QUANTUMHIVE/FABRICA-DE-AGENTES.git",
])
def test_reconoce_las_formas_de_escribir_un_remoto(remoto):
    assert identificador_de_remoto(remoto) == "CEO-QUANTUMHIVE/FABRICA-DE-AGENTES"


def test_conserva_las_mayusculas_porque_la_base_las_guarda_asi():
    assert identificador_de_remoto(
        "https://github.com/CEO-QUANTUMHIVE/SOLO-MOTOR-DE-VOZ-.git"
    ) == "CEO-QUANTUMHIVE/SOLO-MOTOR-DE-VOZ-"


def test_un_remoto_que_no_es_github_no_da_identificador():
    assert identificador_de_remoto("https://gitlab.com/alguien/algo.git") is None


def test_sin_remoto_no_hay_identificador():
    assert identificador_de_remoto("") is None


# ── Recorrer la carpeta ───────────────────────────────────────────────────

def git(raiz: Path, *argumentos: str) -> None:
    subprocess.run(["git", "-C", str(raiz), *argumentos],
                   capture_output=True, text=True, check=True)


@pytest.fixture
def federacion():
    base = Path(tempfile.mkdtemp(prefix="quantumcore-federacion-"))
    try:
        yield base
    finally:
        shutil.rmtree(base, ignore_errors=True)


def repo(base: Path, nombre: str, remoto: str | None) -> Path:
    raiz = base / nombre
    raiz.mkdir(parents=True)
    git(raiz, "init", "-b", "main")
    if remoto:
        git(raiz, "remote", "add", "origin", remoto)
    return raiz


def test_encuentra_los_repositorios_y_su_origen(federacion):
    repo(federacion, "FABRICA DE WEBS", "https://github.com/CEO-QUANTUMHIVE/webs-inteligentes.git")
    repo(federacion, "MOTOR", "git@github.com:CEO-QUANTUMHIVE/SOLO-MOTOR-DE-VOZ-.git")

    modulos = descubrir_modulos(federacion, {})
    por_carpeta = {m.carpeta.name: m for m in modulos}

    assert por_carpeta["FABRICA DE WEBS"].identificador == "CEO-QUANTUMHIVE/webs-inteligentes"
    assert por_carpeta["MOTOR"].identificador == "CEO-QUANTUMHIVE/SOLO-MOTOR-DE-VOZ-"


def test_una_carpeta_sin_git_no_es_un_modulo(federacion):
    (federacion / "FABRICA DE AVATARES").mkdir()
    repo(federacion, "CON-GIT", "https://github.com/CEO-QUANTUMHIVE/algo.git")

    nombres = {m.carpeta.name for m in descubrir_modulos(federacion, {})}
    assert nombres == {"CON-GIT"}


def test_marca_cual_esta_dado_de_alta_y_cual_no(federacion):
    repo(federacion, "REGISTRADO", "https://github.com/CEO-QUANTUMHIVE/uno.git")
    repo(federacion, "SUELTO", "https://github.com/CEO-QUANTUMHIVE/dos.git")

    registrados = {"CEO-QUANTUMHIVE/uno": "departamento-uno"}
    modulos = {m.carpeta.name: m for m in descubrir_modulos(federacion, registrados)}

    assert modulos["REGISTRADO"].departamento == "departamento-uno"
    assert modulos["REGISTRADO"].registrado is True
    assert modulos["SUELTO"].departamento is None
    assert modulos["SUELTO"].registrado is False


def test_el_orden_es_estable_para_que_los_puertos_no_bailen(federacion):
    """A cada módulo se le asigna un puerto por su lugar en la lista."""
    for nombre in ["zeta", "alfa", "media"]:
        repo(federacion, nombre, f"https://github.com/CEO-QUANTUMHIVE/{nombre}.git")

    primera = [m.carpeta.name for m in descubrir_modulos(federacion, {})]
    segunda = [m.carpeta.name for m in descubrir_modulos(federacion, {})]
    assert primera == segunda == sorted(primera)


def test_un_modulo_sabe_si_lleva_la_formula(federacion):
    """La formula: skills, grafo, reglas y memoria proyectada."""
    raiz = repo(federacion, "COMPLETO", "https://github.com/CEO-QUANTUMHIVE/x.git")
    (raiz / ".claude" / "skills").mkdir(parents=True)
    (raiz / "graphify-out").mkdir()
    (raiz / "AGENTS.md").write_text("reglas\n", encoding="utf-8")
    (raiz / "MEMORIA.md").write_text("memoria\n", encoding="utf-8")
    (raiz / ".mcp.json").write_text("{}\n", encoding="utf-8")

    modulo = descubrir_modulos(federacion, {})[0]
    assert modulo.faltantes() == []


def test_dice_que_le_falta_a_un_modulo_incompleto(federacion):
    repo(federacion, "PELADO", "https://github.com/CEO-QUANTUMHIVE/y.git")
    faltantes = descubrir_modulos(federacion, {})[0].faltantes()
    assert ".claude/skills" in faltantes
    assert "MEMORIA.md" in faltantes


def test_es_un_modulo_con_lo_que_hace_falta_para_levantar_su_ceo(federacion):
    raiz = repo(federacion, "X", "https://github.com/CEO-QUANTUMHIVE/z.git")
    modulo = descubrir_modulos(federacion, {"CEO-QUANTUMHIVE/z": "depto"})[0]
    assert isinstance(modulo, Modulo)
    assert modulo.carpeta == raiz
