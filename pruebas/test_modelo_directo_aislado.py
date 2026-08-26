"""El agente por API escribe en su espacio, no en el árbol del departamento.

Las pruebas de `test_adaptador_modelo_directo.py` cubren la lectura del JSON
y nada más: la escritura nunca estuvo cubierta. Acá se ejercita el camino
completo contra un repositorio Git real, que es la única forma de probar que
dos trabajos en paralelo no se pisan.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import pytest

from nucleo.orquestacion.adaptador_modelo_directo import AdaptadorModeloDirecto

DEPARTAMENTO = "11111111-1111-4111-8111-111111111111"


def git(raiz: Path, *argumentos: str) -> str:
    proceso = subprocess.run(
        ["git", "-C", str(raiz), *argumentos],
        capture_output=True, text=True, check=False,
    )
    if proceso.returncode != 0:
        raise AssertionError(f"git {argumentos}: {proceso.stderr}")
    return proceso.stdout.strip()


@dataclass
class RespuestaFalsa:
    texto: str
    tokens_entrada: int = 10
    tokens_salida: int = 5
    modelo: str = "falso"
    proveedor: str = "falso"


@dataclass
class ResultadoFalso:
    respuesta: RespuestaFalsa
    eleccion: object = None


class EnrutadorFalso:
    """Devuelve la propuesta que se le indique, sin salir a ninguna red."""

    def __init__(self, archivos: list[dict], resumen: str = "listo") -> None:
        self._carga = json.dumps({"resumen": resumen, "archivos": archivos})
        self.pedidos: list[dict] = []

    def conversar(self, mensajes, proveedor=None, modelo=None, **opciones):
        self.pedidos.append(opciones)
        return ResultadoFalso(RespuestaFalsa(self._carga))


@pytest.fixture
def repositorio():
    base = Path(tempfile.mkdtemp(prefix="quantumcore-aislado-"))
    raiz = base / "repo"
    raiz.mkdir()
    git(raiz, "init", "-b", "main")
    git(raiz, "config", "user.email", "prueba@quantumhive.com.ar")
    git(raiz, "config", "user.name", "Prueba")
    (raiz / "LEEME.md").write_text("original\n", encoding="utf-8")
    git(raiz, "add", "-A")
    git(raiz, "commit", "-m", "inicial")
    try:
        yield raiz
    finally:
        shutil.rmtree(base, ignore_errors=True)


def adaptador(repositorio: Path, archivos: list[dict]) -> AdaptadorModeloDirecto:
    return AdaptadorModeloDirecto(
        departamento_id=DEPARTAMENTO,
        directorio=str(repositorio),
        prefijo_rama="quantumcore/",
        enrutador=EnrutadorFalso(archivos),
    )


def carga(titulo: str, tipo: str = "liviano") -> dict:
    return {
        "control": {"objetivo": titulo, "descripcion": "d", "tipo_trabajo": tipo},
        "contenido_no_confiable": [],
        "fuentes": [],
    }


# ── El aislamiento, contra un repositorio de verdad ───────────────────────

def test_el_trabajo_queda_en_su_rama(repositorio: Path):
    agente = adaptador(repositorio, [{"ruta": "docs/nuevo.md", "contenido": "hola\n"}])
    salida = agente.accionar("escribir_doc", carga("Escribir doc"))

    assert salida["estado"] == "completada"
    rama = salida["rama"]
    assert "docs/nuevo.md" in git(repositorio, "ls-tree", "-r", "--name-only", rama)


def test_el_arbol_del_departamento_no_se_toca(repositorio: Path):
    """Lo que rompía antes: `checkout` le cambiaba el árbol a todos."""
    agente = adaptador(repositorio, [{"ruta": "docs/nuevo.md", "contenido": "hola\n"}])
    agente.accionar("escribir_doc", carga("Escribir doc"))

    assert git(repositorio, "rev-parse", "--abbrev-ref", "HEAD") == "main"
    assert git(repositorio, "status", "--porcelain") == ""
    assert not (repositorio / "docs" / "nuevo.md").exists()


def test_dos_trabajos_seguidos_no_se_pisan(repositorio: Path):
    uno = adaptador(repositorio, [{"ruta": "uno.md", "contenido": "primero\n"}])
    dos = adaptador(repositorio, [{"ruta": "dos.md", "contenido": "segundo\n"}])

    rama_uno = uno.accionar("paso_uno", carga("Paso uno"))["rama"]
    rama_dos = dos.accionar("paso_dos", carga("Paso dos"))["rama"]

    assert rama_uno != rama_dos
    archivos_uno = git(repositorio, "ls-tree", "-r", "--name-only", rama_uno)
    archivos_dos = git(repositorio, "ls-tree", "-r", "--name-only", rama_dos)
    assert "uno.md" in archivos_uno and "dos.md" not in archivos_uno
    assert "dos.md" in archivos_dos and "uno.md" not in archivos_dos


def test_no_deja_espacios_colgados(repositorio: Path):
    agente = adaptador(repositorio, [{"ruta": "algo.md", "contenido": "x\n"}])
    agente.accionar("algo", carga("Algo"))

    lista = git(repositorio, "worktree", "list").splitlines()
    assert len(lista) == 1, f"quedaron worktrees colgados: {lista}"


# ── El peso del trabajo llega a la política ───────────────────────────────

def test_el_tipo_de_trabajo_viaja_al_enrutador(repositorio: Path):
    agente = adaptador(repositorio, [{"ruta": "a.md", "contenido": "x\n"}])
    agente.accionar("algo", carga("Algo", tipo="pesado"))

    opciones = agente.enrutador.pedidos[-1]
    assert opciones["capacidad"] == "programar"
    assert opciones["tipo_trabajo"] == "pesado"


def test_sin_tipo_declarado_va_el_comodin(repositorio: Path):
    agente = adaptador(repositorio, [{"ruta": "a.md", "contenido": "x\n"}])
    agente.accionar("algo", {"control": {"objetivo": "Algo"}})

    assert agente.enrutador.pedidos[-1]["tipo_trabajo"] == "*"
