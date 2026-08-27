"""El CEO de un departamento, atendiendo por HTTP.

Hasta acá un CEO era un proceso que reclamaba trabajo de la base y lo
ejecutaba. Para hablarle desde el panel —o para que otro departamento le
consulte algo— hace falta que además atienda pedidos.

El contrato ya estaba escrito del lado del cliente en `AdaptadorOpenCode`:
tres rutas y un `Authorization: Bearer`. Esto es la otra mitad, y se prueba
levantando el servidor de verdad y hablándole con ese mismo adaptador: si
las dos mitades no coinciden, la prueba falla.
"""

from __future__ import annotations

import threading
from typing import Any

import pytest

from nucleo.orquestacion.adaptador_departamento import AdaptadorDeDepartamento
from nucleo.orquestacion.adaptador_opencode import AdaptadorOpenCode, ErrorDeConexion
from nucleo.orquestacion.servidor_ceo import crear_servidor

DEPARTAMENTO = "11111111-1111-4111-8111-111111111111"
TOKEN = "un-token-de-prueba-largo-y-aburrido"


class EjecutorFalso:
    """Hace de `EjecutorDeAgente` sin ejecutar nada."""

    def __init__(self, salida: dict[str, Any] | None = None, error: Exception | None = None):
        self.llamadas: list[dict[str, Any]] = []
        self._salida = salida or {"estado": "completada", "resumen": "listo"}
        self._error = error

    def ejecutar(self, trabajo: dict[str, Any]) -> dict[str, Any]:
        self.llamadas.append(trabajo)
        if self._error:
            raise self._error
        return self._salida


def contexto_falso(recurso: str, parametros: dict[str, Any]) -> dict[str, Any]:
    return {"recurso": recurso, "parametros": parametros, "filas": []}


@pytest.fixture
def servidor():
    ejecutor = EjecutorFalso()
    httpd = crear_servidor(
        departamento_id=DEPARTAMENTO,
        codigo="fabrica-de-webs",
        token=TOKEN,
        ejecutor=ejecutor,
        consultar=contexto_falso,
        puerto=0,
    )
    hilo = threading.Thread(target=httpd.serve_forever, daemon=True)
    hilo.start()
    puerto = httpd.server_address[1]
    try:
        yield f"http://127.0.0.1:{puerto}", ejecutor
    finally:
        httpd.shutdown()
        httpd.server_close()


def adaptador(endpoint: str, token: str = TOKEN) -> AdaptadorOpenCode:
    return AdaptadorOpenCode(endpoint=endpoint, token=token, departamento_id=DEPARTAMENTO)


# ── Las dos mitades hablan el mismo idioma ────────────────────────────────

def test_el_adaptador_generico_puede_describirlo(servidor):
    endpoint, _ = servidor
    descripcion = adaptador(endpoint).describir()
    assert descripcion["departamento_id"] == DEPARTAMENTO
    assert descripcion["codigo"] == "fabrica-de-webs"
    assert "accionar" in descripcion["capacidades"]


def test_el_servidor_cumple_el_contrato_de_departamento(servidor):
    endpoint, _ = servidor
    assert isinstance(adaptador(endpoint), AdaptadorDeDepartamento)


def test_una_consulta_llega_con_su_recurso_y_parametros(servidor):
    endpoint, _ = servidor
    salida = adaptador(endpoint).consultar("memoria", {"limite": 3})
    assert salida["recurso"] == "memoria"
    assert salida["parametros"] == {"limite": 3}


def test_una_accion_llega_al_ejecutor(servidor):
    endpoint, ejecutor = servidor
    salida = adaptador(endpoint).accionar("escribir_readme", {"objetivo": "README"})
    assert salida["estado"] == "completada"
    assert ejecutor.llamadas[0]["departamento_id"] == DEPARTAMENTO
    assert ejecutor.llamadas[0]["instruccion_control"]["objetivo"] == "README"


# ── Lo que se rechaza ─────────────────────────────────────────────────────

def test_sin_token_no_atiende(servidor):
    endpoint, _ = servidor
    with pytest.raises(ErrorDeConexion):
        adaptador(endpoint, token="").describir()


def test_con_el_token_equivocado_tampoco(servidor):
    endpoint, ejecutor = servidor
    with pytest.raises(ErrorDeConexion):
        adaptador(endpoint, token="otro-token").accionar("algo", {})
    assert ejecutor.llamadas == [], "no debe ejecutar nada sin autorizar"


def test_un_departamento_ajeno_se_rechaza(servidor):
    """Un CEO atiende su departamento y ninguno más."""
    endpoint, ejecutor = servidor
    otro = AdaptadorOpenCode(
        endpoint=endpoint, token=TOKEN,
        departamento_id="22222222-2222-4222-8222-222222222222",
    )
    with pytest.raises(ErrorDeConexion):
        otro.accionar("algo", {})
    assert ejecutor.llamadas == []


def test_una_ruta_desconocida_no_existe(servidor):
    endpoint, _ = servidor
    import urllib.error
    import urllib.request
    peticion = urllib.request.Request(
        endpoint + "/v1/otra-cosa", headers={"Authorization": f"Bearer {TOKEN}"}
    )
    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(peticion, timeout=5)
    assert error.value.code == 404


def test_si_el_agente_falla_no_filtra_el_detalle_interno():
    """Un error del agente no puede devolver rastros ni rutas al que pregunta."""
    ejecutor = EjecutorFalso(error=RuntimeError("clave secreta en el mensaje"))
    httpd = crear_servidor(
        departamento_id=DEPARTAMENTO, codigo="x", token=TOKEN,
        ejecutor=ejecutor, consultar=contexto_falso, puerto=0,
    )
    hilo = threading.Thread(target=httpd.serve_forever, daemon=True)
    hilo.start()
    try:
        with pytest.raises(ErrorDeConexion) as error:
            adaptador(f"http://127.0.0.1:{httpd.server_address[1]}").accionar("algo", {})
        assert "clave secreta" not in str(error.value)
    finally:
        httpd.shutdown()
        httpd.server_close()
