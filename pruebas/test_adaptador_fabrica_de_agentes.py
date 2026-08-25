"""Pruebas del contrato exacto con el CEO de Fábrica de Agentes."""

import json
import urllib.error
from unittest.mock import MagicMock, patch

import pytest

from nucleo.orquestacion.adaptador_departamento import AdaptadorDeDepartamento
from nucleo.orquestacion.adaptador_fabrica_de_agentes import (
    AdaptadorFabricaDeAgentes,
    ErrorDeConexionFabrica,
    ErrorDeContratoFabrica,
)

TOKEN = "token-local-de-prueba"


def adaptador(*, actor=None):
    return AdaptadorFabricaDeAgentes(
        endpoint="http://127.0.0.1:8765/", token=TOKEN, token_actor=actor
    )


def respuesta(datos):
    simulada = MagicMock()
    simulada.__enter__ = lambda self: self
    simulada.__exit__ = MagicMock(return_value=False)
    simulada.read.return_value = json.dumps(datos).encode()
    return simulada


def solicitud_completa():
    return {
        "trabajo_id": "trabajo-001",
        "clave_idempotencia": "idem-001",
        "departamento": "fabrica-de-agentes",
        "repositorio": r"C:\Users\sergio\Desktop\FABRICA-DE-AGENTES",
        "tipo_trabajo": "analizar_codigo",
        "titulo": "Analizar contrato",
        "objetivo": "Revisar el contrato autorizado.",
        "resultado_esperado": "Evidencia estructurada.",
        "rama": "quantumcore/trabajo-001",
        "worker": "codex-local",
        "cerebro": "openai",
        "modelo": "codex",
        "tiempo_maximo_segundos": 300,
        "presupuesto_maximo_usd": 1.0,
        "herramientas_permitidas": ["leer_archivos"],
        "auditoria": {
            "solicitado_por": "quantumcore",
            "correlacion_id": "corr-001",
        },
    }


def test_cumple_el_protocolo():
    assert isinstance(adaptador(), AdaptadorDeDepartamento)


def test_describir_usa_la_identidad_logica_correcta():
    with patch("urllib.request.urlopen", return_value=respuesta({"codigo": "fabrica-de-agentes"})) as abrir:
        adaptador().describir()
    peticion = abrir.call_args[0][0]
    assert peticion.method == "GET"
    assert peticion.full_url.endswith(
        "/v1/departamentos/fabrica-de-agentes/descripcion"
    )


def test_consultar_traduce_al_contrato_exacto_y_conserva_correlacion():
    with patch("urllib.request.urlopen", return_value=respuesta({"solo_lectura": True})) as abrir:
        resultado = adaptador().consultar(
            "arquitectura", {"correlacion_id": "corr-lectura-001"}
        )
    cuerpo = json.loads(abrir.call_args[0][0].data)
    assert cuerpo == {
        "tipo": "arquitectura",
        "correlacion_id": "corr-lectura-001",
    }
    assert resultado["solo_lectura"] is True


def test_consulta_no_admite_parametros_libres():
    with pytest.raises(ErrorDeContratoFabrica, match="no_permitidos"):
        adaptador().consultar("salud", {"comando": "dir"})


def test_token_actor_viaja_solo_en_cabecera():
    with patch("urllib.request.urlopen", return_value=respuesta({})) as abrir:
        adaptador(actor="sesion-supabase").consultar("tenant", {"tenant": "negocio-a"})
    peticion = abrir.call_args[0][0]
    assert peticion.get_header("X-quantumcore-actor-token") == "sesion-supabase"
    assert b"sesion-supabase" not in peticion.data


def test_accion_envia_el_control_plano_sin_sobre_generico():
    control = solicitud_completa()
    with patch("urllib.request.urlopen", return_value=respuesta({"estado": "rechazado"})) as abrir:
        adaptador().accionar("analizar_codigo", control)
    cuerpo = json.loads(abrir.call_args[0][0].data)
    assert cuerpo == control
    assert "control" not in cuerpo
    assert "accion" not in cuerpo


def test_accion_incompleta_falla_sin_hacer_red():
    with patch("urllib.request.urlopen") as abrir:
        with pytest.raises(ErrorDeContratoFabrica, match="solicitud_accion_incompleta"):
            adaptador().accionar("analizar_codigo", {"trabajo_id": "t1"})
    abrir.assert_not_called()


def test_accion_exige_coincidencia_del_tipo():
    with pytest.raises(ErrorDeContratoFabrica, match="tipo_trabajo_no_coincide"):
        adaptador().accionar("ejecutar_pruebas", solicitud_completa())


def test_token_no_aparece_en_repr_ni_url():
    assert TOKEN not in repr(adaptador())
    with patch("urllib.request.urlopen", return_value=respuesta({})) as abrir:
        adaptador().describir()
    assert TOKEN not in abrir.call_args[0][0].full_url


def test_error_http_y_de_red_se_normalizan():
    fallo = urllib.error.HTTPError("url", 503, "caido", {}, None)
    fallo.read = lambda: b'{"error":"no disponible"}'
    with patch("urllib.request.urlopen", side_effect=fallo):
        with pytest.raises(ErrorDeConexionFabrica, match="503"):
            adaptador().describir()
    with patch("urllib.request.urlopen", side_effect=TimeoutError("agotado")):
        with pytest.raises(ErrorDeConexionFabrica, match="error_red"):
            adaptador().describir()


def test_respuesta_debe_ser_objeto_json():
    with patch("urllib.request.urlopen", return_value=respuesta(["invalido"])):
        with pytest.raises(ErrorDeConexionFabrica, match="respuesta_no_estructurada"):
            adaptador().describir()
