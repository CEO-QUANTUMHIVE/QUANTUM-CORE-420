"""Más de una cuenta del mismo proveedor.

Hasta acá `RegistroDeProveedores` sabía leer una sola credencial por
proveedor: una región de AWS, un proyecto de GCP, un endpoint de Azure,
siempre desde el mismo nombre de variable fijo. Cuando Sergio tiene «cuatro
correos, dos Azure, dos GCP» (ver la migración `20260816130000_inventario_de
_proveedores.sql`), declarar una segunda cuenta pisaba a la primera: las dos
leían la misma variable de entorno.

Estas pruebas fijan el contrato de la solución: lo que no es secreto (perfil
de AWS, proyecto de GCP, endpoint de Azure) se declara directo en
`ProveedorDeclarado`, igual que ya se hace con `url_base`. Lo que sí es
secreto sigue viniendo de una variable de entorno propia por cuenta, vía
`variable_clave` -eso ya funcionaba, no hace falta tocarlo-.
"""

from unittest.mock import MagicMock, patch

from nucleo.proveedores.adaptador_aws_cli import AdaptadorAWSCLI
from nucleo.proveedores.adaptador_compatible_openai import AdaptadorCompatibleOpenAI
from nucleo.proveedores.adaptador_gemini import AdaptadorGemini
from nucleo.proveedores.registro import ProveedorDeclarado, RegistroDeProveedores


# ── AWS Bedrock: dos cuentas, dos perfiles de la CLI ────────────────────────

def _registro_aws_dos_cuentas(region_por_defecto: str = "us-east-1"):
    registro = RegistroDeProveedores({"AWS_BEDROCK_REGION": region_por_defecto})
    registro.declarar_personalizado(ProveedorDeclarado(
        codigo="aws-bedrock-cuenta-scrap", nombre="AWS Bedrock (scrap)",
        dialecto="aws_cli", url_base="", variable_clave="", modelos=(),
        perfil="quantumhive-scrap",
    ))
    registro.declarar_personalizado(ProveedorDeclarado(
        codigo="aws-bedrock-cuenta-voz", nombre="AWS Bedrock (voz)",
        dialecto="aws_cli", url_base="", variable_clave="", modelos=(),
        perfil="quantumhive-voz", region="us-west-2",
    ))
    return registro


@patch("nucleo.proveedores.registro.ruta_aws_cli", return_value="/usr/bin/aws")
def test_dos_cuentas_de_aws_quedan_disponibles_por_separado(_ruta):
    registro = _registro_aws_dos_cuentas()
    assert registro.esta_disponible("aws-bedrock-cuenta-scrap")
    assert registro.esta_disponible("aws-bedrock-cuenta-voz")


@patch("nucleo.proveedores.registro.ruta_aws_cli", return_value="/usr/bin/aws")
def test_cada_cuenta_de_aws_arma_el_adaptador_con_su_propio_perfil(_ruta):
    registro = _registro_aws_dos_cuentas()
    scrap = registro.obtener("aws-bedrock-cuenta-scrap")
    voz = registro.obtener("aws-bedrock-cuenta-voz")
    assert isinstance(scrap, AdaptadorAWSCLI) and isinstance(voz, AdaptadorAWSCLI)
    assert scrap.perfil == "quantumhive-scrap"
    assert voz.perfil == "quantumhive-voz"


@patch("nucleo.proveedores.registro.ruta_aws_cli", return_value="/usr/bin/aws")
def test_una_cuenta_de_aws_puede_pisar_la_region_por_defecto(_ruta):
    registro = _registro_aws_dos_cuentas(region_por_defecto="us-east-1")
    assert registro.obtener("aws-bedrock-cuenta-scrap").region == "us-east-1"
    assert registro.obtener("aws-bedrock-cuenta-voz").region == "us-west-2"


@patch("nucleo.proveedores.registro.ruta_aws_cli", return_value="/usr/bin/aws")
def test_la_cuenta_original_de_aws_sigue_andando_sin_tocar_nada(_ruta):
    """El catálogo de siempre (`aws-bedrock`, sin perfil declarado) no cambia."""
    registro = RegistroDeProveedores({"AWS_BEDROCK_REGION": "us-east-1", "AWS_PROFILE": "default"})
    adaptador = registro.obtener("aws-bedrock")
    assert adaptador.region == "us-east-1"
    assert adaptador.perfil == "default"


# ── Vertex AI: dos proyectos de GCP ──────────────────────────────────────────

def _registro_vertex_dos_cuentas():
    registro = RegistroDeProveedores({
        "GCP_ACCESS_TOKEN_SCRAP": "token-scrap",
        "GCP_ACCESS_TOKEN_VOZ": "token-voz",
    })
    registro.declarar_personalizado(ProveedorDeclarado(
        codigo="vertex-scrap", nombre="Vertex (scrap)", dialecto="vertex",
        url_base="", variable_clave="GCP_ACCESS_TOKEN_SCRAP", modelos=(),
        proyecto_gcp="quantumhive-scrap-123", ubicacion_gcp="us-east4",
    ))
    registro.declarar_personalizado(ProveedorDeclarado(
        codigo="vertex-voz", nombre="Vertex (voz)", dialecto="vertex",
        url_base="", variable_clave="GCP_ACCESS_TOKEN_VOZ", modelos=(),
        proyecto_gcp="quantumhive-voz-456", ubicacion_gcp="us-central1",
    ))
    return registro


def test_dos_proyectos_de_vertex_quedan_disponibles_sin_pisarse():
    registro = _registro_vertex_dos_cuentas()
    assert registro.esta_disponible("vertex-scrap")
    assert registro.esta_disponible("vertex-voz")


def test_cada_proyecto_de_vertex_arma_su_propia_url():
    registro = _registro_vertex_dos_cuentas()
    simulada = MagicMock()
    simulada.__enter__ = lambda self: self
    simulada.__exit__ = MagicMock(return_value=False)
    simulada.read.return_value = b'{"candidates":[{"content":{"parts":[{"text":"ok"}]},"finishReason":"STOP"}]}'
    with patch("urllib.request.urlopen", return_value=simulada) as abrir:
        registro.obtener("vertex-scrap").conversar(
            [__import__("nucleo.proveedores.adaptador_proveedor", fromlist=["Mensaje"]).Mensaje("usuario", "hola")],
            "gemini-2.5-flash",
        )
    assert "quantumhive-scrap-123" in abrir.call_args[0][0].full_url
    assert "us-east4" in abrir.call_args[0][0].full_url


def test_vertex_sin_proyecto_declarado_sigue_cayendo_al_entorno_compartido():
    """El catálogo de siempre (`vertex`) no cambia: sigue leyendo GCP_PROJECT."""
    registro = RegistroDeProveedores({"GCP_ACCESS_TOKEN": "t", "GCP_PROJECT": "compartido"})
    assert registro.esta_disponible("vertex")
    assert registro.obtener("vertex").proyecto == "compartido"


# ── Azure OpenAI: dos endpoints ──────────────────────────────────────────────

def _registro_azure_dos_cuentas():
    registro = RegistroDeProveedores({
        "AZURE_API_KEY_SCRAP": "clave-scrap",
        "AZURE_API_KEY_VOZ": "clave-voz",
    })
    registro.declarar_personalizado(ProveedorDeclarado(
        codigo="azure-scrap", nombre="Azure (scrap)", dialecto="compatible_openai",
        url_base="", variable_clave="AZURE_API_KEY_SCRAP", modelos=(),
        es_azure=True, endpoint_azure="https://scrap.openai.azure.com",
        despliegue_azure="gpt-4o-scrap",
    ))
    registro.declarar_personalizado(ProveedorDeclarado(
        codigo="azure-voz", nombre="Azure (voz)", dialecto="compatible_openai",
        url_base="", variable_clave="AZURE_API_KEY_VOZ", modelos=(),
        es_azure=True, endpoint_azure="https://voz.openai.azure.com",
        despliegue_azure="gpt-4o-voz",
    ))
    return registro


def test_dos_cuentas_de_azure_quedan_disponibles_por_separado():
    registro = _registro_azure_dos_cuentas()
    assert registro.esta_disponible("azure-scrap")
    assert registro.esta_disponible("azure-voz")


def test_cada_cuenta_de_azure_arma_su_propia_url_de_despliegue():
    registro = _registro_azure_dos_cuentas()
    scrap = registro.obtener("azure-scrap")
    voz = registro.obtener("azure-voz")
    assert isinstance(scrap, AdaptadorCompatibleOpenAI) and isinstance(voz, AdaptadorCompatibleOpenAI)
    assert "scrap.openai.azure.com" in scrap.url_base
    assert "voz.openai.azure.com" in voz.url_base


def test_azure_sin_declarar_sigue_cayendo_al_entorno_compartido():
    """El catálogo de siempre (`azure`) no cambia: sigue leyendo AZURE_OPENAI_*."""
    registro = RegistroDeProveedores({
        "AZURE_OPENAI_API_KEY": "c", "AZURE_OPENAI_ENDPOINT": "https://x.openai.azure.com",
    })
    assert registro.esta_disponible("azure")
    assert "x.openai.azure.com" in registro.obtener("azure").url_base
