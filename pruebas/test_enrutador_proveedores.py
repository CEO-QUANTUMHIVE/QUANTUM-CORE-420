"""Pruebas del router de cerebros de Dominus."""

import json
from unittest.mock import MagicMock, patch

import pytest

from nucleo.proveedores.adaptador_compatible_openai import AdaptadorCompatibleOpenAI
from nucleo.proveedores.adaptador_gemini import AdaptadorGemini
from nucleo.proveedores.adaptador_proveedor import (
    AdaptadorDeProveedor,
    ErrorDeProveedor,
    Mensaje,
)
from nucleo.proveedores.enrutador import (
    EnrutadorDeProveedores,
    NingunProveedorDisponible,
)
from nucleo.proveedores.registro import (
    ProveedorDeclarado,
    ProveedorNoRegistrado,
    RegistroDeProveedores,
)


def respuesta_openai(texto="hola"):
    simulada = MagicMock()
    simulada.__enter__ = lambda self: self
    simulada.__exit__ = MagicMock(return_value=False)
    simulada.read.return_value = json.dumps({
        "model": "openai/gpt-oss-120b",
        "choices": [{"message": {"content": texto}, "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 10, "completion_tokens": 4},
    }).encode()
    return simulada


def respuesta_gemini(texto="hola"):
    simulada = MagicMock()
    simulada.__enter__ = lambda self: self
    simulada.__exit__ = MagicMock(return_value=False)
    simulada.read.return_value = json.dumps({
        "candidates": [{"content": {"parts": [{"text": texto}]}, "finishReason": "STOP"}],
        "usageMetadata": {"promptTokenCount": 8, "candidatesTokenCount": 3},
    }).encode()
    return simulada


CONVERSACION = [
    Mensaje("sistema", "Sos Dominus, el CEO general de QuantumHive."),
    Mensaje("usuario", "¿Cómo viene la Fábrica Web?"),
]


# ── Mensajes ──────────────────────────────────────────────────────────────

def test_un_rol_desconocido_se_rechaza():
    with pytest.raises(ValueError, match="rol"):
        Mensaje("jefe", "hola")


# ── Adaptador compatible con OpenAI ───────────────────────────────────────

def adaptador_groq():
    return AdaptadorCompatibleOpenAI(
        nombre="groq", url_base="https://api.groq.com/openai/v1", clave="clave-falsa"
    )


def test_el_adaptador_compatible_cumple_el_protocolo():
    assert isinstance(adaptador_groq(), AdaptadorDeProveedor)


def test_traduce_los_roles_al_vocabulario_de_la_api():
    with patch("urllib.request.urlopen", return_value=respuesta_openai()) as abrir:
        adaptador_groq().conversar(CONVERSACION, "openai/gpt-oss-120b")
    cuerpo = json.loads(abrir.call_args[0][0].data)
    assert [m["role"] for m in cuerpo["messages"]] == ["system", "user"]


def test_devuelve_texto_modelo_y_consumo():
    with patch("urllib.request.urlopen", return_value=respuesta_openai("todo bien")):
        r = adaptador_groq().conversar(CONVERSACION, "openai/gpt-oss-120b")
    assert r.texto == "todo bien"
    assert r.proveedor == "groq"
    assert r.tokens_entrada == 10 and r.tokens_salida == 4


def test_la_clave_no_aparece_en_la_representacion():
    assert "clave-falsa" not in repr(adaptador_groq())


def test_un_error_http_se_convierte_en_error_de_proveedor():
    import urllib.error
    fallo = urllib.error.HTTPError("u", 429, "Too Many Requests", {}, None)
    fallo.read = lambda: b'{"error": "rate limit"}'
    with patch("urllib.request.urlopen", side_effect=fallo):
        with pytest.raises(ErrorDeProveedor, match="429"):
            adaptador_groq().conversar(CONVERSACION, "m")


def test_una_conversacion_vacia_se_rechaza():
    with pytest.raises(ValueError):
        adaptador_groq().conversar([], "m")


# ── Adaptador Gemini ──────────────────────────────────────────────────────

def test_gemini_separa_el_sistema_de_los_turnos():
    with patch("urllib.request.urlopen", return_value=respuesta_gemini()) as abrir:
        AdaptadorGemini(clave="clave-falsa").conversar(CONVERSACION, "gemini-2.5-flash")
    cuerpo = json.loads(abrir.call_args[0][0].data)
    assert "systemInstruction" in cuerpo
    assert [t["role"] for t in cuerpo["contents"]] == ["user"]


def test_gemini_no_pone_la_clave_en_la_url():
    with patch("urllib.request.urlopen", return_value=respuesta_gemini()) as abrir:
        AdaptadorGemini(clave="clave-falsa").conversar(CONVERSACION, "gemini-2.5-flash")
    peticion = abrir.call_args[0][0]
    assert "clave-falsa" not in peticion.full_url
    assert peticion.get_header("X-goog-api-key") == "clave-falsa"


def test_gemini_informa_cuando_lo_bloquean():
    simulada = MagicMock()
    simulada.__enter__ = lambda self: self
    simulada.__exit__ = MagicMock(return_value=False)
    simulada.read.return_value = json.dumps(
        {"candidates": [], "promptFeedback": {"blockReason": "SAFETY"}}
    ).encode()
    with patch("urllib.request.urlopen", return_value=simulada):
        with pytest.raises(ErrorDeProveedor, match="SAFETY"):
            AdaptadorGemini(clave="c").conversar(CONVERSACION, "gemini-2.5-flash")


# ── Registro ──────────────────────────────────────────────────────────────

def test_un_proveedor_con_clave_queda_disponible():
    registro = RegistroDeProveedores({"GROQ_API_KEY": "clave"})
    assert registro.esta_disponible("groq")
    assert [p.codigo for p in registro.listar_disponibles()] == ["groq"]


def test_un_proveedor_sin_clave_no_esta_disponible():
    assert not RegistroDeProveedores({}).esta_disponible("groq")


def test_azure_necesita_ademas_su_endpoint():
    assert not RegistroDeProveedores({"AZURE_OPENAI_API_KEY": "c"}).esta_disponible("azure")
    completo = RegistroDeProveedores(
        {"AZURE_OPENAI_API_KEY": "c", "AZURE_OPENAI_ENDPOINT": "https://x.openai.azure.com"}
    )
    assert completo.esta_disponible("azure")


def test_obtener_un_proveedor_sin_clave_dice_que_falta():
    with pytest.raises(ProveedorNoRegistrado, match="GROQ_API_KEY"):
        RegistroDeProveedores({}).obtener("groq")


def test_se_puede_declarar_un_proveedor_propio():
    registro = RegistroDeProveedores({"MI_CLAVE": "c"})
    registro.declarar_personalizado(ProveedorDeclarado(
        codigo="oracle", nombre="Oracle vía proxy", dialecto="compatible_openai",
        url_base="https://proxy.interno/v1", variable_clave="MI_CLAVE",
        modelos=("cohere.command-r",),
    ))
    assert registro.esta_disponible("oracle")
    assert isinstance(registro.obtener("oracle"), AdaptadorCompatibleOpenAI)


def test_el_catalogo_devuelve_un_adaptador_gemini_para_gemini():
    registro = RegistroDeProveedores({"GOOGLE_API_KEY": "c"})
    assert isinstance(registro.obtener("gemini"), AdaptadorGemini)


# ── Enrutador ─────────────────────────────────────────────────────────────

def enrutador(entorno):
    return EnrutadorDeProveedores(RegistroDeProveedores(entorno))


def test_respeta_el_cerebro_que_eligio_sergio():
    eleccion = enrutador({"GROQ_API_KEY": "c", "OPENAI_API_KEY": "c"}).elegir("openai")
    assert eleccion.proveedor == "openai"


def test_respeta_tambien_el_modelo_elegido():
    eleccion = enrutador({"GROQ_API_KEY": "c"}).elegir("groq", "llama-3.3-70b-versatile")
    assert eleccion.modelo == "llama-3.3-70b-versatile"


def test_sin_eleccion_aplica_el_orden_de_preferencia():
    assert enrutador({"OPENAI_API_KEY": "c", "GROQ_API_KEY": "c"}).elegir().proveedor == "groq"


def test_elegir_un_proveedor_sin_credencial_falla():
    with pytest.raises(ProveedorNoRegistrado):
        enrutador({"GROQ_API_KEY": "c"}).elegir("openai")


def test_sin_ningun_proveedor_configurado_avisa():
    with pytest.raises(NingunProveedorDisponible):
        enrutador({}).elegir()


def test_conversar_usa_el_proveedor_elegido():
    with patch("urllib.request.urlopen", return_value=respuesta_openai("respondo")):
        resultado = enrutador({"GROQ_API_KEY": "c"}).conversar(CONVERSACION)
    assert resultado.respuesta.texto == "respondo"
    assert resultado.eleccion.proveedor == "groq"
    assert resultado.alternativas_usadas == []


def test_si_el_elegido_falla_pasa_a_la_alternativa_y_lo_registra():
    import urllib.error
    fallo = urllib.error.HTTPError("u", 503, "caido", {}, None)
    fallo.read = lambda: b"{}"

    llamadas = {"n": 0}

    def responder(*args, **kwargs):
        llamadas["n"] += 1
        if llamadas["n"] == 1:
            raise fallo
        return respuesta_openai("desde la alternativa")

    with patch("urllib.request.urlopen", side_effect=responder):
        resultado = enrutador({"GROQ_API_KEY": "c", "OPENAI_API_KEY": "c"}).conversar(CONVERSACION)

    assert resultado.respuesta.texto == "desde la alternativa"
    assert resultado.eleccion.proveedor == "openai"
    assert resultado.alternativas_usadas == ["groq"]
    assert "503" in resultado.motivos[0]


def test_se_puede_prohibir_la_alternativa():
    import urllib.error
    fallo = urllib.error.HTTPError("u", 503, "caido", {}, None)
    fallo.read = lambda: b"{}"
    with patch("urllib.request.urlopen", side_effect=fallo):
        with pytest.raises(NingunProveedorDisponible):
            enrutador({"GROQ_API_KEY": "c", "OPENAI_API_KEY": "c"}).conversar(
                CONVERSACION, permitir_alternativa=False
            )


# ── Vertex AI ─────────────────────────────────────────────────────────────

def test_vertex_necesita_token_y_proyecto():
    assert not RegistroDeProveedores({"GCP_ACCESS_TOKEN": "t"}).esta_disponible("vertex")
    assert not RegistroDeProveedores({"GCP_PROJECT": "p"}).esta_disponible("vertex")
    assert RegistroDeProveedores({"GCP_ACCESS_TOKEN": "t", "GCP_PROJECT": "p"}).esta_disponible("vertex")


def test_vertex_arma_la_url_del_proyecto_y_la_region():
    registro = RegistroDeProveedores(
        {"GCP_ACCESS_TOKEN": "token-falso", "GCP_PROJECT": "mi-proyecto", "GCP_LOCATION": "us-east4"}
    )
    with patch("urllib.request.urlopen", return_value=respuesta_gemini()) as abrir:
        registro.obtener("vertex").conversar(CONVERSACION, "gemini-2.5-flash")
    peticion = abrir.call_args[0][0]
    assert "us-east4-aiplatform.googleapis.com" in peticion.full_url
    assert "projects/mi-proyecto/locations/us-east4" in peticion.full_url


def test_vertex_autentica_con_bearer_y_no_con_clave_de_api():
    registro = RegistroDeProveedores({"GCP_ACCESS_TOKEN": "token-falso", "GCP_PROJECT": "p"})
    with patch("urllib.request.urlopen", return_value=respuesta_gemini()) as abrir:
        registro.obtener("vertex").conversar(CONVERSACION, "gemini-2.5-flash")
    peticion = abrir.call_args[0][0]
    assert peticion.get_header("Authorization") == "Bearer token-falso"
    assert peticion.get_header("X-goog-api-key") is None
    assert "token-falso" not in peticion.full_url


def test_vertex_entra_en_la_preferencia_despues_de_groq():
    entorno = {"GCP_ACCESS_TOKEN": "t", "GCP_PROJECT": "p", "OPENAI_API_KEY": "c"}
    assert enrutador(entorno).elegir().proveedor == "vertex"
