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
    confirmar_lo_que_haya,
    confirmar_o_reconocer_commit,
    huella_actual,
    espacio_para_rama,
    ruta_de_espacio,
)

AUTOR = ("Prueba", "prueba@quantumhive.com.ar")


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


# ── El ruido del grafo no es trabajo ──────────────────────────────────────
#
# Se delegó un arreglo a un CEO. El agente no encontró el archivo -estaba en
# otra rama- y no escribió una línea. Pero el watcher de Graphify regenera
# `graphify-out/` solo, así que el árbol quedó sucio igual, `confirmar_lo_que_haya`
# vio cambios y confirmó: el trabajo se cerró como COMPLETADO con un commit que
# sólo tenía ruido de grafo. Un fallo tapado se ve igual que un sistema sano.


def test_solo_el_grafo_cambiado_no_cuenta_como_trabajo(repositorio: Path):
    """Si lo único que se movió es graphify-out, el agente no hizo nada."""
    grafo = repositorio / "graphify-out"
    grafo.mkdir()
    (grafo / "graph.json").write_text("nodos originales\n", encoding="utf-8")
    git(repositorio, "add", "-A")
    git(repositorio, "commit", "-m", "grafo inicial")
    cabeza = git(repositorio, "rev-parse", "HEAD")

    # El watcher regenera el grafo; el agente no tocó nada más.
    (grafo / "graph.json").write_text("nodos regenerados por el watcher\n", encoding="utf-8")

    huella = confirmar_lo_que_haya(repositorio, "Arreglo que no pasó", AUTOR)

    assert huella is None, "el ruido del grafo se confirmó como si fuera trabajo"
    assert git(repositorio, "rev-parse", "HEAD") == cabeza, "hubo un commit que no debía existir"


def test_un_worktree_anidado_no_cuenta_como_trabajo(repositorio: Path):
    """Una CLI no puede cerrar una entrega dejando sólo su infraestructura."""
    carpeta = repositorio / ".worktrees"
    carpeta.mkdir()
    (carpeta / "resto.txt").write_text("no es producto\n", encoding="utf-8")
    cabeza = git(repositorio, "rev-parse", "HEAD")

    huella = confirmar_lo_que_haya(repositorio, "Entrega falsa", AUTOR)

    assert huella is None
    assert git(repositorio, "rev-parse", "HEAD") == cabeza


def test_trabajo_real_se_confirma_sin_arrastrar_el_grafo(repositorio: Path):
    """Con trabajo real, el commit lleva el archivo del agente, no el grafo.

    El grafo se reconstruye en el repositorio de verdad al reintegrar; meter
    la versión que regeneró un worktree sólo genera conflictos como los que ya
    costaron un merge a mano.
    """
    grafo = repositorio / "graphify-out"
    grafo.mkdir()
    (grafo / "graph.json").write_text("v1\n", encoding="utf-8")
    git(repositorio, "add", "-A")
    git(repositorio, "commit", "-m", "grafo inicial")

    # El agente escribe de verdad, y el watcher además regenera el grafo.
    (repositorio / "arreglo.py").write_text("print('arreglado')\n", encoding="utf-8")
    (grafo / "graph.json").write_text("v2 regenerado\n", encoding="utf-8")

    huella = confirmar_lo_que_haya(repositorio, "El arreglo de verdad", AUTOR)

    assert huella is not None
    tocados = git(repositorio, "show", "--name-only", "--format=", "HEAD").split()
    assert "arreglo.py" in tocados
    assert not any(t.startswith("graphify-out") for t in tocados), (
        "el commit arrastró el grafo regenerado y eso genera conflictos al reintegrar"
    )
    # El grafo sigue sucio en el árbol -no se perdió-, sólo no se confirmó.
    assert "graphify-out/graph.json" in git(repositorio, "status", "--porcelain")


def test_confirma_trabajo_aunque_graphify_este_ignorado(repositorio: Path):
    (repositorio / ".gitignore").write_text("graphify-out/\n", encoding="utf-8")
    git(repositorio, "add", ".gitignore")
    git(repositorio, "commit", "-m", "ignorar grafo")
    grafo = repositorio / "graphify-out"
    grafo.mkdir()
    (grafo / "graph.json").write_text("ruido\n", encoding="utf-8")
    (repositorio / "trabajo.txt").write_text("real\n", encoding="utf-8")

    huella = confirmar_lo_que_haya(repositorio, "Trabajo real", AUTOR)

    assert huella is not None
    assert "trabajo.txt" in git(repositorio, "show", "--name-only", "--format=", "HEAD")
    assert "graphify-out" not in git(repositorio, "show", "--name-only", "--format=", "HEAD")


def test_reconoce_el_commit_que_hizo_el_agente(repositorio: Path):
    cabeza_inicial = huella_actual(repositorio)
    (repositorio / "hecho_por_agente.txt").write_text("listo\n", encoding="utf-8")
    git(repositorio, "add", "hecho_por_agente.txt")
    git(repositorio, "commit", "-m", "trabajo del agente")

    huella = confirmar_o_reconocer_commit(
        repositorio, cabeza_inicial, "respaldo", AUTOR
    )

    assert huella == git(repositorio, "rev-parse", "--short", "HEAD")


def test_sin_archivos_ni_commit_sigue_siendo_sin_cambios(repositorio: Path):
    cabeza_inicial = huella_actual(repositorio)

    assert confirmar_o_reconocer_commit(
        repositorio, cabeza_inicial, "nada", AUTOR
    ) is None
