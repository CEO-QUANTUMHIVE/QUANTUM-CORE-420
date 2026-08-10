from uuid import uuid4

import pytest

from nucleo.orquestacion.servicio_orquestador import (
    ServicioOrquestador,
    SolicitudDeTrabajo,
    huella_token,
)


class RepositorioFalso:
    def __init__(self):
        self.llamadas = []

    def _guardar(self, nombre, datos, respuesta):
        self.llamadas.append((nombre, datos))
        return respuesta

    def crear_trabajo(self, **datos):
        return self._guardar("crear", datos, {"id": str(uuid4()), **datos})

    def reclamar_trabajo(self, **datos):
        return self._guardar("reclamar", datos, {"id": str(uuid4())})

    def renovar_reserva(self, **datos):
        return self._guardar("renovar", datos, True)

    def publicar_avance(self, **datos):
        return self._guardar("avance", datos, True)

    def completar_trabajo(self, **datos):
        return self._guardar("completar", datos, uuid4())


def solicitud_valida():
    return SolicitudDeTrabajo(
        objetivo_id=uuid4(),
        departamento_id=uuid4(),
        repositorio_id=uuid4(),
        titulo="Implementar contrato",
        instruccion_control={"tipo": "codigo", "version": 1},
        criterios_aceptacion=["pruebas verdes"],
        perfil_ejecucion="codigo-controlado@v1",
        alcance={"rutas": ["nucleo"]},
        clave_idempotencia="trabajo-0001",
    )


def test_servicio_delega_sin_guardar_cola_en_memoria():
    repo = RepositorioFalso()
    servicio = ServicioOrquestador(repo)
    creado = servicio.crear_trabajo(solicitud_valida())
    assert creado["titulo"] == "Implementar contrato"
    assert repo.llamadas[0][0] == "crear"


def test_reclamo_persiste_solo_huella_del_token():
    repo = RepositorioFalso()
    servicio = ServicioOrquestador(repo)
    token = "t" * 40
    servicio.reclamar_trabajo(
        departamento_id=uuid4(), repositorio_id=uuid4(), agente_id=None,
        nodo_id=uuid4(), token_reserva=token,
    )
    datos = repo.llamadas[-1][1]
    assert datos["huella_token"] == huella_token(token)
    assert token not in datos.values()


def test_rechaza_secretos_en_el_control():
    repo = RepositorioFalso()
    servicio = ServicioOrquestador(repo)
    solicitud = solicitud_valida()
    contaminada = SolicitudDeTrabajo(
        **{**solicitud.__dict__, "instruccion_control": {"password": "no"}}
    )
    with pytest.raises(ValueError, match="secretos"):
        servicio.crear_trabajo(contaminada)
