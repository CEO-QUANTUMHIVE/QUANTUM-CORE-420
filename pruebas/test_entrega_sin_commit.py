"""Un trabajo con rama que no dejó commit no está completado.

El 27/08 se delegó una auditoría a Inteligencia Interna. El CEO informó
`COMPLETADO`, la base guardó `estado='completado'` y `avance={}`... y no
existía el archivo pedido, ni un commit en la rama, ni nada en el árbol. El
agente había corrido, respondido que sí, y no escrito una sola línea.

`confirmar_lo_que_haya` ya se negaba a hacer un commit vacío -eso estaba
bien-, pero devolver `None` no alcanzaba: el adaptador seguía informando
`completada` igual, y el trabajo se cerraba como hecho.

Es la trampa del cuaderno con otra cara: «un fallo tapado se ve igual que un
sistema sano». Un trabajo que pidió una rama y no dejó commit no es un
trabajo terminado, es un trabajo que falló sin avisar.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import patch

import pytest

from nucleo.orquestacion.adaptador_claude_code import AdaptadorClaudeCode
from nucleo.orquestacion.adaptador_codex import AdaptadorCodex
from nucleo.orquestacion.adaptador_harness import AdaptadorHarness

DEPARTAMENTO = "11111111-1111-4111-8111-111111111111"
RAMA = "quantumcore/una-rama"


def _adaptadores():
    comun = {"departamento_id": DEPARTAMENTO, "directorio": ".", "prefijo_rama": "quantumcore/"}
    return [
        ("codex", AdaptadorCodex(**comun)),
        ("claude-code", AdaptadorClaudeCode(**comun)),
        ("harness", AdaptadorHarness(**comun)),
    ]


class _EspacioFalso:
    """Hace de `espacio_para_rama` sin tocar git."""

    def __init__(self, ruta="/tmp/espacio"):
        self.ruta = ruta

    def __enter__(self):
        return self.ruta

    def __exit__(self, *_):
        return False


@pytest.mark.parametrize("nombre,adaptador", _adaptadores())
def test_sin_commit_la_accion_no_puede_decir_que_completo(nombre, adaptador):
    """El agente contestó, pero no escribió: eso no es trabajo terminado."""
    modulo = type(adaptador).__module__
    with patch(f"{modulo}.espacio_para_rama", return_value=_EspacioFalso()), \
         patch(f"{modulo}.confirmar_lo_que_haya", return_value=None), \
         patch.object(type(adaptador), "_ejecutar",
                      return_value={"estado": "completada", "resultado": "listo"}):
        salida = adaptador.accionar("auditar", {"rama": RAMA, "titulo": "Auditar"})

    assert salida["estado"] == "fallida", (
        f"{nombre}: informó «{salida['estado']}» sin haber dejado un commit"
    )
    assert salida["commit"] is None
    assert "sin_cambios" in str(salida.get("resultado", "")), (
        f"{nombre}: el motivo tiene que decir que no escribió nada"
    )


@pytest.mark.parametrize("nombre,adaptador", _adaptadores())
def test_con_commit_si_completa(nombre, adaptador):
    modulo = type(adaptador).__module__
    with patch(f"{modulo}.espacio_para_rama", return_value=_EspacioFalso()), \
         patch(f"{modulo}.confirmar_lo_que_haya", return_value="abc1234"), \
         patch.object(type(adaptador), "_ejecutar",
                      return_value={"estado": "completada", "resultado": "listo"}):
        salida = adaptador.accionar("escribir", {"rama": RAMA, "titulo": "Escribir"})

    assert salida["estado"] == "completada"
    assert salida["commit"] == "abc1234"


@pytest.mark.parametrize("nombre,adaptador", _adaptadores())
def test_si_el_agente_ya_fallo_no_se_le_cambia_el_motivo(nombre, adaptador):
    """Un fallo propio del agente conserva su motivo: es más informativo."""
    modulo = type(adaptador).__module__
    with patch(f"{modulo}.espacio_para_rama", return_value=_EspacioFalso()), \
         patch(f"{modulo}.confirmar_lo_que_haya", return_value=None), \
         patch.object(type(adaptador), "_ejecutar",
                      return_value={"estado": "fallida", "resultado": "se quedó sin cuota"}):
        salida = adaptador.accionar("x", {"rama": RAMA})

    assert salida["estado"] == "fallida"
    assert "cuota" in salida["resultado"]
