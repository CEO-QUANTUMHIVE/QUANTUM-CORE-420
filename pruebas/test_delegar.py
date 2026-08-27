"""La herramienta con la que cualquier sesión hace de Dominus.

Lo que se fija acá es lo que no depende de la base: que la clave de
idempotencia sea estable y legible, y que un departamento inexistente se
rechace con un mensaje que diga qué hacer en vez de reventar contra el SQL.
"""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import MagicMock

import pytest

from herramientas.delegar import (
    DepartamentoDesconocido,
    clave_de_idempotencia,
    delegar,
)

MOMENTO = datetime(2026, 8, 27, 15, 4, 5, tzinfo=timezone.utc)


# ── Clave de idempotencia ─────────────────────────────────────────────────

def test_la_clave_sale_del_titulo_y_se_puede_leer():
    assert clave_de_idempotencia("Redactar el README", MOMENTO) == \
        "redactar-el-readme-20260827150405"


def test_la_clave_aguanta_acentos_y_signos():
    """Los títulos vienen en español: la clave no puede romperse por una ñ."""
    clave = clave_de_idempotencia("Añadir documentación (§4) ¡ya!", MOMENTO)
    assert clave == "anadir-documentacion-4-ya-20260827150405"
    assert clave.isascii()


def test_dos_titulos_distintos_no_comparten_clave():
    a = clave_de_idempotencia("Escribir el README", MOMENTO)
    b = clave_de_idempotencia("Escribir las pruebas", MOMENTO)
    assert a != b


def test_un_titulo_sin_letras_igual_da_una_clave_valida():
    assert clave_de_idempotencia("¿¡...!?", MOMENTO) == "trabajo-20260827150405"


def test_la_clave_no_se_desborda_con_un_titulo_larguisimo():
    clave = clave_de_idempotencia("palabra " * 60, MOMENTO)
    assert len(clave) <= 40 + 1 + 14


# ── Delegación ────────────────────────────────────────────────────────────

def _cursor(fila_departamento):
    cursor = MagicMock()
    cursor.fetchone.side_effect = [
        fila_departamento,
        [{"trabajo_id": "t-1", "rama": "quantumcore/algo"}],
    ]
    return cursor


def test_un_departamento_que_no_existe_se_rechaza_con_una_pista():
    """Sin esto el error sale del SQL y no dice cómo arreglarlo."""
    cursor = _cursor(None)
    with pytest.raises(DepartamentoDesconocido) as error:
        delegar(cursor, "fabrica-inventada", "t", "o", "r", "liviano")
    assert "--listar" in str(error.value)


def test_un_departamento_activo_recibe_el_trabajo():
    cursor = _cursor(["f91e959c-801d-4f90-bc8d-a607b26657eb"])
    salida = delegar(cursor, "fabrica-de-agentes", "Redactar el README",
                     "objetivo", "resultado", "liviano")
    assert salida["trabajo_id"] == "t-1"


def test_solo_se_delega_a_departamentos_activos():
    """Un departamento pausado no debe recibir trabajo que nadie va a tomar."""
    cursor = _cursor(["id"])
    delegar(cursor, "motor-de-voz", "t", "o", "r", "pesado")
    consulta = cursor.execute.call_args_list[0][0][0]
    assert "estado = 'activo'" in consulta


def test_el_tipo_de_trabajo_viaja_tal_cual_a_la_base():
    cursor = _cursor(["id"])
    delegar(cursor, "motor-de-voz", "t", "o", "r", "pesado")
    parametros = cursor.execute.call_args_list[1][0][1]
    assert parametros[-1] == "pesado"
