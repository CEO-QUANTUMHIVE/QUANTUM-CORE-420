"""Pruebas de RegistroDeDepartamentos.

El registro mantiene departamentos, responsables y conexiones. Su fuente de
verdad es la base (`api_quantumcore.departamentos_conectados`), no un
diccionario en memoria. Lo único que vive en memoria son los adaptadores,
porque son objetos de tiempo de ejecución.
"""

import pytest

from nucleo.orquestacion.registro_departamentos import (
    DepartamentoDesconocido,
    DepartamentoDuplicado,
    DepartamentoNoDisponible,
    DepartamentoNoRegistrado,
    RegistroDeDepartamentos,
)
from pruebas.test_adaptador_departamento import AdaptadorFalso

WEB = "11111111-1111-4111-8111-111111111111"
VOZ = "22222222-2222-4222-8222-222222222222"


def fila(departamento_id=WEB, codigo="fabrica-web", estado="activo",
         ceo_agente_id="ceo-web", conexion_estado="saludable"):
    return {
        "departamento_id": departamento_id,
        "codigo": codigo,
        "nombre": codigo.replace("-", " ").title(),
        "estado": estado,
        "ceo_agente_id": ceo_agente_id,
        "conexion_codigo": f"{codigo}-https" if conexion_estado else None,
        "conexion_transporte": "https" if conexion_estado else None,
        "conexion_estado": conexion_estado,
    }


class RepositorioFalso:
    def __init__(self, filas=None):
        self.filas = list(filas) if filas is not None else [fila()]
        self.consultas = 0

    def listar_departamentos_conectados(self):
        self.consultas += 1
        return list(self.filas)


def registro(filas=None):
    return RegistroDeDepartamentos(RepositorioFalso(filas))


# ── Registro y recuperación de adaptadores ────────────────────────────────

def test_registrar_y_obtener_adaptador():
    reg = registro()
    adaptador = AdaptadorFalso(WEB)
    reg.registrar_adaptador(WEB, adaptador)
    assert reg.obtener_adaptador(WEB) is adaptador


def test_obtener_adaptador_no_registrado_lanza():
    reg = registro()
    with pytest.raises(DepartamentoNoRegistrado):
        reg.obtener_adaptador(WEB)


def test_registrar_departamento_inexistente_lanza():
    reg = registro()
    with pytest.raises(DepartamentoDesconocido):
        reg.registrar_adaptador(VOZ, AdaptadorFalso(VOZ))


def test_registrar_dos_veces_lanza():
    reg = registro()
    reg.registrar_adaptador(WEB, AdaptadorFalso(WEB))
    with pytest.raises(DepartamentoDuplicado):
        reg.registrar_adaptador(WEB, AdaptadorFalso(WEB))


def test_registrar_algo_que_no_cumple_el_protocolo_lanza():
    reg = registro()
    with pytest.raises(TypeError):
        reg.registrar_adaptador(WEB, object())


def test_desregistrar_libera_el_lugar():
    reg = registro()
    reg.registrar_adaptador(WEB, AdaptadorFalso(WEB))
    reg.desregistrar_adaptador(WEB)
    with pytest.raises(DepartamentoNoRegistrado):
        reg.obtener_adaptador(WEB)


def test_desregistrar_inexistente_no_lanza():
    registro().desregistrar_adaptador(VOZ)


# ── Aislamiento: estado del departamento y de la conexión ─────────────────

@pytest.mark.parametrize("estado", ["preparacion", "degradado", "pausado", "retirado"])
def test_departamento_que_no_esta_activo_no_entrega_adaptador(estado):
    repositorio = RepositorioFalso([fila()])
    reg = RegistroDeDepartamentos(repositorio)
    reg.registrar_adaptador(WEB, AdaptadorFalso(WEB))
    repositorio.filas = [fila(estado=estado)]
    with pytest.raises(DepartamentoNoDisponible):
        reg.obtener_adaptador(WEB)


def test_conexion_revocada_no_entrega_adaptador():
    repositorio = RepositorioFalso([fila()])
    reg = RegistroDeDepartamentos(repositorio)
    reg.registrar_adaptador(WEB, AdaptadorFalso(WEB))
    repositorio.filas = [fila(conexion_estado="revocado")]
    with pytest.raises(DepartamentoNoDisponible):
        reg.obtener_adaptador(WEB)


def test_la_revocacion_hace_efecto_sin_volver_a_registrar():
    """El estado se revalida en cada llamada, no sólo al registrar (§17.6)."""
    repositorio = RepositorioFalso([fila()])
    reg = RegistroDeDepartamentos(repositorio)
    reg.registrar_adaptador(WEB, AdaptadorFalso(WEB))
    assert reg.obtener_adaptador(WEB) is not None
    repositorio.filas = [fila(conexion_estado="revocado")]
    with pytest.raises(DepartamentoNoDisponible):
        reg.obtener_adaptador(WEB)


def test_departamento_sin_conexion_no_entrega_adaptador():
    reg = registro([fila(conexion_estado=None)])
    reg.registrar_adaptador(WEB, AdaptadorFalso(WEB))
    with pytest.raises(DepartamentoNoDisponible):
        reg.obtener_adaptador(WEB)


# ── Lectura de departamentos ──────────────────────────────────────────────

def test_listar_devuelve_los_departamentos_de_la_base():
    reg = registro([fila(), fila(VOZ, "motor-de-voz")])
    codigos = [d.codigo for d in reg.listar()]
    assert codigos == ["fabrica-web", "motor-de-voz"]


def test_listar_conserva_responsable_y_conexion():
    reg = registro()
    departamento = reg.listar()[0]
    assert departamento.ceo_agente_id == "ceo-web"
    assert departamento.conexion_estado == "saludable"


def test_obtener_departamento_sin_ceo_conserva_el_resto():
    reg = registro([fila(ceo_agente_id=None)])
    departamento = reg.obtener(WEB)
    assert departamento.ceo_agente_id is None
    assert departamento.codigo == "fabrica-web"


def test_obtener_departamento_inexistente_lanza():
    reg = registro()
    with pytest.raises(DepartamentoDesconocido):
        reg.obtener(VOZ)
