"""Cada trabajo escribe en su propio espacio, no en el árbol compartido.

Con un trabajo por vez alcanzaba con hacer `git checkout` en el directorio
del departamento. Con planes de varios pasos hay varios agentes escribiendo
a la vez, y `checkout` cambia el árbol para todos: el que corre segundo
encuentra los archivos del primero, o le pisa los suyos.

`git worktree` da un directorio propio por rama sobre el mismo repositorio.
Los commits quedan en la misma base de objetos, así que la rama y su
historial siguen estando en el repositorio de siempre.

Estas pruebas corren contra repositorios Git reales en un directorio
temporal: un simulacro no probaría el aislamiento, que es justo lo único
que importa acá.
"""

import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from nucleo.orquestacion.espacio_de_trabajo import (
    ErrorDeEspacio,
    espacio_para_rama,
    ruta_de_espacio,
)


def git(raiz: Path, *argumentos: str) -> str:
    proceso = subprocess.run(
        ["git", "-C", str(raiz), *argumentos],
        capture_output=True, text=True, check=False,
    )
    if proceso.returncode != 0:
        raise AssertionError(f"git {argumentos}: {proceso.stderr}")
    return proceso.stdout.strip()


@pytest.fixture
def carpeta():
    """Directorio temporal propio.

    No se usa `tmp_path` a propósito: su directorio base queda a veces con
    permisos rotos en Windows y entonces falla la infraestructura de la
    prueba, no lo que se quiere probar.
    """
    base = Path(tempfile.mkdtemp(prefix="quantumcore-prueba-"))
    try:
        yield base
    finally:
        shutil.rmtree(base, ignore_errors=True)


@pytest.fixture
def repositorio(carpeta: Path) -> Path:
    raiz = carpeta / "repo"
    raiz.mkdir()
    git(raiz, "init", "-b", "main")
    git(raiz, "config", "user.email", "prueba@quantumhive.com.ar")
    git(raiz, "config", "user.name", "Prueba")
    (raiz / "LEEME.md").write_text("original\n", encoding="utf-8")
    git(raiz, "add", "-A")
    git(raiz, "commit", "-m", "inicial")
    return raiz


# ── Aislamiento, que es el punto ──────────────────────────────────────────

def test_dos_espacios_no_se_pisan(repositorio: Path):
    with espacio_para_rama(repositorio, "quantumcore/uno") as uno:
        with espacio_para_rama(repositorio, "quantumcore/dos") as dos:
            (uno / "uno.txt").write_text("del primero\n", encoding="utf-8")
            (dos / "dos.txt").write_text("del segundo\n", encoding="utf-8")

            # Ninguno ve el archivo del otro.
            assert not (uno / "dos.txt").exists()
            assert not (dos / "uno.txt").exists()

            git(uno, "add", "-A")
            git(uno, "commit", "-m", "primero")
            git(dos, "add", "-A")
            git(dos, "commit", "-m", "segundo")

    assert "uno.txt" in git(repositorio, "ls-tree", "--name-only", "quantumcore/uno")
    assert "dos.txt" in git(repositorio, "ls-tree", "--name-only", "quantumcore/dos")


def test_el_arbol_compartido_no_se_toca(repositorio: Path):
    """El directorio del departamento sigue en main y limpio."""
    with espacio_para_rama(repositorio, "quantumcore/algo") as espacio:
        (espacio / "nuevo.txt").write_text("x\n", encoding="utf-8")
        git(espacio, "add", "-A")
        git(espacio, "commit", "-m", "algo")

    assert git(repositorio, "rev-parse", "--abbrev-ref", "HEAD") == "main"
    assert git(repositorio, "status", "--porcelain") == ""
    assert not (repositorio / "nuevo.txt").exists()


def test_el_commit_queda_en_el_repositorio_de_siempre(repositorio: Path):
    """El worktree se retira; el trabajo hecho no se va con él."""
    with espacio_para_rama(repositorio, "quantumcore/persiste") as espacio:
        (espacio / "queda.txt").write_text("y\n", encoding="utf-8")
        git(espacio, "add", "-A")
        git(espacio, "commit", "-m", "queda")

    ramas = git(repositorio, "branch", "--list", "quantumcore/persiste")
    assert "quantumcore/persiste" in ramas
    assert "queda.txt" in git(repositorio, "ls-tree", "--name-only", "quantumcore/persiste")


# ── Ciclo de vida ─────────────────────────────────────────────────────────

def test_el_espacio_se_retira_al_salir(repositorio: Path):
    with espacio_para_rama(repositorio, "quantumcore/temporal") as espacio:
        ruta = espacio
        assert ruta.is_dir()
    assert not ruta.exists()
    assert "temporal" not in git(repositorio, "worktree", "list")


def test_conservar_lo_deja_para_mirarlo(repositorio: Path):
    """Cuando un trabajo falla conviene poder entrar a ver qué quedó."""
    with espacio_para_rama(repositorio, "quantumcore/quedate", conservar=True) as espacio:
        ruta = espacio
    assert ruta.is_dir()
    # Limpieza, para no dejar worktrees colgados entre pruebas.
    git(repositorio, "worktree", "remove", "--force", str(ruta))


def test_una_rama_que_ya_existe_se_reusa(repositorio: Path):
    git(repositorio, "branch", "quantumcore/vieja")
    with espacio_para_rama(repositorio, "quantumcore/vieja") as espacio:
        assert git(espacio, "rev-parse", "--abbrev-ref", "HEAD") == "quantumcore/vieja"


def test_dos_veces_la_misma_rama_da_la_misma_ruta(repositorio: Path):
    primera = ruta_de_espacio(repositorio, "quantumcore/igual")
    segunda = ruta_de_espacio(repositorio, "quantumcore/igual")
    assert primera == segunda


def test_ramas_distintas_dan_rutas_distintas(repositorio: Path):
    assert ruta_de_espacio(repositorio, "a") != ruta_de_espacio(repositorio, "b")


def test_repositorios_distintos_no_comparten_ruta(carpeta: Path):
    assert ruta_de_espacio(carpeta / "uno", "r") != ruta_de_espacio(carpeta / "dos", "r")


# ── Lo que se rechaza ─────────────────────────────────────────────────────

def test_no_se_permite_trabajar_sobre_main(repositorio: Path):
    """La regla del proyecto es que main no se toca, y acá se hace cumplir."""
    with pytest.raises(ErrorDeEspacio):
        with espacio_para_rama(repositorio, "main"):
            pass


def test_tampoco_master(repositorio: Path):
    with pytest.raises(ErrorDeEspacio):
        with espacio_para_rama(repositorio, "master"):
            pass


def test_un_directorio_que_no_es_repositorio_se_rechaza(carpeta: Path):
    with pytest.raises(ErrorDeEspacio):
        with espacio_para_rama(carpeta, "quantumcore/x"):
            pass


def test_el_espacio_se_retira_aunque_el_trabajo_falle(repositorio: Path):
    ruta = None
    with pytest.raises(RuntimeError):
        with espacio_para_rama(repositorio, "quantumcore/rota") as espacio:
            ruta = espacio
            raise RuntimeError("el agente explotó")
    assert ruta is not None and not ruta.exists()
