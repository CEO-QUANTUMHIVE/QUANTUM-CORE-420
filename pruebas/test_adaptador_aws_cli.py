"""Pruebas del adaptador Bedrock que usa la sesión local de AWS CLI."""

import json
import subprocess
from unittest.mock import patch

import pytest

from nucleo.proveedores.adaptador_aws_cli import AdaptadorAWSCLI
from nucleo.proveedores.adaptador_proveedor import (
    AdaptadorDeProveedor,
    ErrorDeProveedor,
    Mensaje,
)
from nucleo.proveedores.registro import RegistroDeProveedores


CONVERSACION = [
    Mensaje("sistema", "Sos Dominus."),
    Mensaje("usuario", "¿Cómo viene el trabajo?"),
]


def proceso_exitoso(texto: str = "Todo en orden") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess(
        args=[],
        returncode=0,
        stdout=json.dumps(
            {
                "output": {"message": {"content": [{"text": texto}]}},
                "usage": {"inputTokens": 12, "outputTokens": 5, "totalTokens": 17},
                "metrics": {"latencyMs": 320},
                "stopReason": "end_turn",
            }
        ),
        stderr="",
    )


def test_cumple_el_contrato_de_proveedor():
    adaptador = AdaptadorAWSCLI(region="us-east-1", ejecutable="aws")
    assert isinstance(adaptador, AdaptadorDeProveedor)


def test_invoca_converse_sin_shell_y_traduce_los_roles():
    adaptador = AdaptadorAWSCLI(region="us-east-1", ejecutable="aws.exe")
    with patch("subprocess.run", return_value=proceso_exitoso()) as ejecutar:
        respuesta = adaptador.conversar(CONVERSACION, "amazon.nova-2-lite-v1:0")

    argumentos = ejecutar.call_args.args[0]
    cuerpo = json.loads(argumentos[argumentos.index("--cli-input-json") + 1])
    assert argumentos[:3] == ["aws.exe", "bedrock-runtime", "converse"]
    assert ejecutar.call_args.kwargs["shell"] is False
    assert cuerpo["system"] == [{"text": "Sos Dominus."}]
    assert cuerpo["messages"][0]["role"] == "user"
    assert respuesta.texto == "Todo en orden"
    assert respuesta.tokens_entrada == 12
    assert respuesta.tokens_salida == 5


def test_un_error_de_aws_cli_se_convierte_en_error_de_proveedor():
    fallo = subprocess.CompletedProcess(
        args=[], returncode=255, stdout="", stderr="The SSO session has expired"
    )
    with patch("subprocess.run", return_value=fallo):
        with pytest.raises(ErrorDeProveedor, match="aws login"):
            AdaptadorAWSCLI(region="us-east-1", ejecutable="aws").conversar(
                CONVERSACION, "amazon.nova-2-lite-v1:0"
            )


def test_el_registro_exige_cli_y_region_y_construye_el_adaptador():
    with patch("nucleo.proveedores.registro.ruta_aws_cli", return_value="aws.exe"):
        assert not RegistroDeProveedores({}).esta_disponible("aws-bedrock")
        registro = RegistroDeProveedores({"AWS_BEDROCK_REGION": "us-east-1"})
        assert registro.esta_disponible("aws-bedrock")
        assert isinstance(registro.obtener("aws-bedrock"), AdaptadorAWSCLI)


def test_fuerza_utf8_en_la_cli_porque_un_emoji_la_rompe():
    """Un emoji en la respuesta tiraba abajo la llamada entera.

    AWS CLI v2 es un binario congelado de Python. En Windows escribe su
    salida con la codificación del sistema —cp1252— y ante cualquier carácter
    fuera de ese juego muere con «'charmap' codec can't encode character».
    Verificado contra Bedrock real: pasaba con Sonnet 4.6, con Haiku 4.5 y con
    Nova, o sea con cualquier modelo, porque depende de lo que conteste.

    `PYTHONIOENCODING` no alcanza sobre un binario congelado; el que sí
    funciona es el modo UTF-8 del intérprete.
    """
    adaptador = AdaptadorAWSCLI(nombre="aws-bedrock", region="us-east-1")
    with patch("subprocess.run", return_value=proceso_exitoso()) as ejecutar:
        adaptador.conversar([Mensaje(rol="usuario", contenido="hola")], "modelo", 0.0, 64)

    entorno = ejecutar.call_args.kwargs["env"]
    assert entorno["PYTHONUTF8"] == "1"


def test_el_entorno_heredado_no_se_pierde():
    """La CLI necesita el resto del entorno para encontrar la sesión de AWS."""
    adaptador = AdaptadorAWSCLI(nombre="aws-bedrock", region="us-east-1")
    with patch.dict("os.environ", {"AWS_PROFILE_PRUEBA": "x"}, clear=False):
        with patch("subprocess.run", return_value=proceso_exitoso()) as ejecutar:
            adaptador.conversar([Mensaje(rol="usuario", contenido="hola")], "m", 0.0, 64)

    assert ejecutar.call_args.kwargs["env"]["AWS_PROFILE_PRUEBA"] == "x"
