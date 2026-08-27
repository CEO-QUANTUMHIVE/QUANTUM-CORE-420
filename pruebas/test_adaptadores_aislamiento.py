"""Los agentes de CLI escriben en su propio espacio, no en el árbol de Sergio.

El 27/08 se delegó un README a la Fábrica con Codex de ejecutor. El trabajo
terminó `COMPLETADO`, el README estaba bien escrito... y quedó como una
modificación suelta en el árbol de trabajo del repositorio, sobre la rama que
estuviera abierta en ese momento. La rama que la delegación había anunciado
—`quantumcore/redactar-el-readme-...`— no se creó nunca.

La causa: a los adaptadores de CLI se les pide la rama **en el texto del
prompt** y se confía en que el agente la cree. `AdaptadorModeloDirecto` no
tiene ese problema porque escribe él mismo dentro de `espacio_para_rama`.

Confiar en que el agente haga `git checkout` es confiar en que un modelo siga
una instrucción de formato: a veces sí. Con varios CEO corriendo a la vez,
«a veces» significa dos agentes pisándose el árbol y el trabajo del usuario
en el medio.
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

from nucleo.orquestacion.espacio_de_trabajo import confirmar_lo_que_haya

AUTOR = ("CEO de Prueba", "ceo@quantumhive.com.ar")


def _git(raiz: Path, *argumentos: str) -> str:
    proceso = subprocess.run(
        ["git", "-C", str(raiz), *argumentos],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=60, check=True,
    )
    return proceso.stdout.strip()


@pytest.fixture
def carpeta() -> Path:
    """Carpeta temporal propia.

    No se usa `tmp_path`: en Windows su limpieza choca contra los archivos de
    sólo lectura que deja `.git` y la prueba falla por el borrado, no por lo
    que se quería probar. Mismo motivo que en `test_espacio_de_trabajo.py`.
    """
    base = Path(tempfile.mkdtemp(prefix="quantumcore-aislamiento-"))
    try:
        yield base
    finally:
        shutil.rmtree(base, ignore_errors=True)


@pytest.fixture
def repositorio(carpeta: Path) -> Path:
    raiz = carpeta / "repo"
    raiz.mkdir()
    _git(raiz, "init", "-b", "main")
    _git(raiz, "config", "user.email", "prueba@quantumhive.com.ar")
    _git(raiz, "config", "user.name", "Prueba")
    (raiz / "LEEME.md").write_text("original\n", encoding="utf-8")
    _git(raiz, "add", "LEEME.md")
    _git(raiz, "commit", "-m", "inicial")
    return raiz


def test_lo_que_dejo_el_agente_queda_confirmado(repositorio: Path):
    (repositorio / "NUEVO.md").write_text("lo escribió el agente\n", encoding="utf-8")
    huella = confirmar_lo_que_haya(repositorio, "Agregar NUEVO.md", AUTOR)
    assert huella, "tiene que devolver la huella del commit"
    assert not _git(repositorio, "status", "--porcelain"), \
        "no puede quedar nada suelto despues de confirmar"


def test_tambien_confirma_lo_que_el_agente_modifico(repositorio: Path):
    """El caso real: el agente reescribe un archivo que ya existia."""
    (repositorio / "LEEME.md").write_text("reescrito por el agente\n", encoding="utf-8")
    confirmar_lo_que_haya(repositorio, "Reescribir LEEME", AUTOR)
    assert not _git(repositorio, "status", "--porcelain")
    assert "reescrito" in _git(repositorio, "show", "HEAD:LEEME.md")


def test_si_el_agente_no_escribio_nada_lo_dice_y_no_confirma(repositorio: Path):
    """Un commit vacio haria pasar por trabajo hecho algo que no se hizo."""
    assert confirmar_lo_que_haya(repositorio, "Nada", AUTOR) is None
    assert _git(repositorio, "rev-list", "--count", "HEAD") == "1"


def test_el_autor_del_commit_es_el_ceo_y_no_quien_corre_el_proceso(repositorio: Path):
    (repositorio / "NUEVO.md").write_text("x\n", encoding="utf-8")
    confirmar_lo_que_haya(repositorio, "Agregar", AUTOR)
    assert _git(repositorio, "log", "-1", "--format=%an") == "CEO de Prueba"


def test_el_mensaje_se_recorta_a_una_linea_de_asunto(repositorio: Path):
    (repositorio / "NUEVO.md").write_text("x\n", encoding="utf-8")
    confirmar_lo_que_haya(
        repositorio, "Un titulo larguisimo " * 10 + "\nsegunda linea", AUTOR
    )
    asunto = _git(repositorio, "log", "-1", "--format=%s")
    assert len(asunto) <= 72
    assert "\n" not in asunto
