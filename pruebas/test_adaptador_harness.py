"""Pruebas del AdaptadorHarness (DeepSeek Harness, `dsh`).

`dsh` cierra un casillero que faltaba: un agente que **ejecuta comandos** y no
está atado a un modelo caro. `AdaptadorModeloDirecto` es barato pero no corre
nada; `AdaptadorClaudeCode` corre todo pero gasta créditos.

Igual que los otros adaptadores de CLI, esto sólo traduce: invoca el binario
en modo headless dentro del repositorio y devuelve lo que dijo.
"""

import subprocess
from unittest.mock import MagicMock, patch

import pytest

from nucleo.orquestacion.adaptador_departamento import AdaptadorDeDepartamento
from nucleo.orquestacion.adaptador_harness import (
    AdaptadorHarness,
    ErrorDeAgente,
    LecturaNoGarantizada,
)

DEPARTAMENTO = "11111111-1111-4111-8111-111111111111"


def adaptador(**cambios):
    datos = {
        "departamento_id": DEPARTAMENTO,
        "directorio": r"C:\repos\fabrica-web",
        "prefijo_rama": "quantumcore/",
    }
    datos.update(cambios)
    return AdaptadorHarness(**datos)


def salida(texto="listo", codigo=0, error=""):
    proceso = MagicMock()
    proceso.returncode = codigo
    proceso.stdout = texto
    proceso.stderr = error
    return proceso


def control():
    return {
        "control": {"objetivo": "Escribir el README", "descripcion": "Contar qué hace"},
        "contenido_no_confiable": [],
        "fuentes": [],
    }


# ── Contrato ──────────────────────────────────────────────────────────────

def test_cumple_el_contrato_de_departamento():
    assert isinstance(adaptador(), AdaptadorDeDepartamento)


def test_describir_declara_el_agente_sin_ejecutarlo():
    descripcion = adaptador().describir()
    assert descripcion["departamento_id"] == DEPARTAMENTO
    assert descripcion["agente"] == "harness"
    assert "accionar" in descripcion["capacidades"]


def test_describir_no_lanza_ningun_proceso():
    with patch("subprocess.run") as corrida:
        adaptador().describir()
    corrida.assert_not_called()


# ── Accionar ──────────────────────────────────────────────────────────────

def test_accionar_invoca_dsh_en_modo_headless_dentro_del_repositorio():
    with patch("subprocess.run", return_value=salida()) as corrida:
        adaptador().accionar("escribir_readme", control())

    argumentos, opciones = corrida.call_args[0], corrida.call_args[1]
    orden = argumentos[0]
    assert orden[0] == "dsh"
    assert "--profile" in orden and orden[orden.index("--profile") + 1] == "headless"
    assert opciones["cwd"] == r"C:\repos\fabrica-web"


def test_accionar_pasa_la_peticion_como_ultimo_argumento():
    """dsh toma el trabajo como argumento posicional, no por bandera."""
    with patch("subprocess.run", return_value=salida()) as corrida:
        adaptador().accionar("escribir_readme", control())

    orden = corrida.call_args[0][0]
    assert "Escribir el README" in orden[-1]


def test_accionar_devuelve_lo_que_imprimio_el_agente():
    with patch("subprocess.run", return_value=salida("quedó el README\n")):
        resultado = adaptador().accionar("escribir_readme", control())

    assert resultado["estado"] == "completada"
    assert resultado["resultado"] == "quedó el README"


def test_no_inventa_consumo_que_el_modo_headless_no_reporta():
    """El headless imprime la respuesta final y nada más. Cero es honesto."""
    with patch("subprocess.run", return_value=salida()):
        resultado = adaptador().accionar("escribir_readme", control())

    assert resultado["costo_usd"] == 0.0
    assert resultado["tokens_entrada"] == 0
    assert resultado["tokens_salida"] == 0
    assert resultado["sesion_id"] is None


def test_el_perfil_se_puede_cambiar():
    with patch("subprocess.run", return_value=salida()) as corrida:
        adaptador(perfil="mio").accionar("escribir_readme", control())

    orden = corrida.call_args[0][0]
    assert orden[orden.index("--profile") + 1] == "mio"


# ── Fallos ────────────────────────────────────────────────────────────────

def test_una_salida_distinta_de_cero_es_un_fallo_con_detalle():
    with patch("subprocess.run", return_value=salida(codigo=2, error="sin API key")):
        with pytest.raises(ErrorDeAgente) as error:
            adaptador().accionar("escribir_readme", control())
    assert "sin API key" in str(error.value)


def test_si_no_esta_instalado_lo_dice_con_el_nombre():
    with patch("subprocess.run", side_effect=FileNotFoundError()):
        with pytest.raises(ErrorDeAgente) as error:
            adaptador().accionar("escribir_readme", control())
    assert "dsh" in str(error.value)


def test_el_tiempo_limite_corta_y_lo_informa():
    with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("dsh", 60)):
        with pytest.raises(ErrorDeAgente) as error:
            adaptador(tiempo_limite=60).accionar("escribir_readme", control())
    assert "60" in str(error.value)


# ── Consultar: el contrato exige no modificar estado ──────────────────────

def test_consultar_se_niega_si_no_hay_un_perfil_de_solo_lectura():
    """`dsh` no documenta un perfil que impida escribir.

    El contrato de `AdaptadorDeDepartamento` promete que `consultar` no
    modifica estado. Sin un perfil que lo garantice, correr el agente igual
    sería prometer algo que no se puede cumplir: mejor negarse.
    """
    with patch("subprocess.run") as corrida:
        with pytest.raises(LecturaNoGarantizada):
            adaptador().consultar("ramas", {})
    corrida.assert_not_called()


def test_consultar_usa_el_perfil_de_lectura_cuando_se_declara():
    with patch("subprocess.run", return_value=salida("main, quantumcore/x")) as corrida:
        resultado = adaptador(perfil_lectura="solo-lectura").consultar("ramas", {})

    orden = corrida.call_args[0][0]
    assert orden[orden.index("--profile") + 1] == "solo-lectura"
    assert resultado["resultado"] == "main, quantumcore/x"
