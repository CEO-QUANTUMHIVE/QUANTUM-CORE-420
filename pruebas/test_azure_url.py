"""Azure arma su URL distinto: el modelo es parte de la ruta.

En Azure OpenAI el «modelo» es el nombre del despliegue y va **adentro** de
la URL: `/openai/deployments/<despliegue>/chat/completions?api-version=...`.
El adaptador compatible pegaba `/chat/completions` al final de la raíz, así
que salía `/openai/deployments/chat/completions`, sin despliegue.

Del lado del panel salía peor —`urlBase` vacío daba `/chat/completions`, una
URL inválida— y el chat caía a la alternativa sin decir por qué. Por eso
Azure figuraba conectado y nunca contestó.
"""

from unittest.mock import patch

from nucleo.proveedores.adaptador_compatible_openai import AdaptadorCompatibleOpenAI
from nucleo.proveedores.adaptador_proveedor import Mensaje
from nucleo.proveedores.registro import RegistroDeProveedores

ENTORNO_AZURE = {
    "AZURE_OPENAI_API_KEY": "clave",
    "AZURE_OPENAI_ENDPOINT": "https://mi-recurso.openai.azure.com",
    "AZURE_OPENAI_DEPLOYMENT": "gpt-5-chat",
}


def url_pedida(adaptador, modelo="gpt-5-chat"):
    with patch("urllib.request.urlopen") as abrir:
        abrir.return_value.__enter__.return_value.read.return_value = (
            b'{"choices":[{"message":{"content":"ok"}}],"usage":{}}'
        )
        adaptador.conversar([Mensaje(rol="usuario", contenido="hola")], modelo, 0.0, 16)
    return abrir.call_args[0][0].full_url


def test_un_proveedor_comun_pega_la_ruta_al_final():
    adaptador = AdaptadorCompatibleOpenAI(
        nombre="groq", url_base="https://api.groq.com/openai/v1", clave="x"
    )
    assert url_pedida(adaptador) == "https://api.groq.com/openai/v1/chat/completions"


def test_azure_mete_el_despliegue_en_la_ruta():
    adaptador = RegistroDeProveedores(ENTORNO_AZURE).obtener("azure")
    url = url_pedida(adaptador)
    assert "/openai/deployments/gpt-5-chat/chat/completions" in url


def test_azure_lleva_la_version_de_api_en_la_consulta():
    adaptador = RegistroDeProveedores(ENTORNO_AZURE).obtener("azure")
    assert "api-version=" in url_pedida(adaptador)


def test_azure_manda_la_clave_en_su_propia_cabecera():
    """Azure no usa `Authorization: Bearer`, usa `api-key`."""
    adaptador = RegistroDeProveedores(ENTORNO_AZURE).obtener("azure")
    assert adaptador.cabeceras_extra.get("api-key") == "clave"


def test_el_despliegue_del_entorno_es_el_modelo_por_defecto():
    registro = RegistroDeProveedores(ENTORNO_AZURE)
    assert registro.modelo_por_defecto("azure") == "gpt-5-chat"
