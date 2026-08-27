"""Los adaptadores de CLI tienen que leer la salida como UTF-8.

El 27/08 el CEO de la Fabrica fallo asi, con Codex de ejecutor:

    UnicodeDecodeError: 'charmap' codec can't decode byte 0x9d
    AttributeError: 'NoneType' object has no attribute 'splitlines'

El segundo error es consecuencia del primero: `subprocess.run(text=True)` sin
`encoding` decodifica con la pagina de codigos del sistema -cp1252 en Windows-,
el hilo lector muere al primer byte que no sabe leer, `proceso.stdout` queda en
`None`, y el que lo parsea revienta con un error que no dice nada del origen.

Es la misma herida que `adaptador_aws_cli.py` ya tenia curada -«Bedrock que
moria con emojis»-, sin aplicar en los otros tres adaptadores. Cualquier
comilla tipografica o emoji en la respuesta del agente rompia la delegacion
entera, y el motivo real nunca llegaba a la base.

Las pruebas van en dos capas a proposito:

1. El contrato que un simulacro si puede ver: que se pasen `encoding` y
   `errors` a `subprocess.run`. Esto es lo que evita la regresion.
2. La realidad que el simulacro no puede ver: que un proceso de verdad que
   escribe UTF-8 se lea entero. Un mock nunca prueba que la decodificacion
   funcione, porque el mock no decodifica nada -trampa 15 y 18-.
"""

from __future__ import annotations

import subprocess
import sys
from unittest.mock import MagicMock, patch

import pytest

from nucleo.orquestacion.adaptador_claude_code import AdaptadorClaudeCode
from nucleo.orquestacion.adaptador_codex import AdaptadorCodex
from nucleo.orquestacion.adaptador_harness import AdaptadorHarness

# Comilla tipografica de cierre: en UTF-8 es E2 80 9D. El 0x9d final es
# justamente el byte que cp1252 no sabe decodificar. Es el caracter exacto
# que rompio la corrida real, no uno inventado.
TEXTO_QUE_ROMPIA = "el agente dijo “listo” y puso un emoji \U0001f680"


# ── Capa 2: la realidad ───────────────────────────────────────────────────

def test_un_proceso_real_que_escribe_utf8_se_lee_entero():
    """Sin `encoding`, esto mismo levanta UnicodeDecodeError en Windows."""
    proceso = subprocess.run(
        [sys.executable, "-c",
         "import sys; sys.stdout.reconfigure(encoding='utf-8'); "
         f"print({TEXTO_QUE_ROMPIA!r})"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    assert proceso.stdout is not None, "stdout no puede volver vacio"
    assert "listo" in proceso.stdout


# ── Capa 1: el contrato ───────────────────────────────────────────────────

DEPARTAMENTO = "11111111-1111-4111-8111-111111111111"
RAMA = "quantumcore/"


def _adaptadores():
    comun = {"departamento_id": DEPARTAMENTO, "directorio": ".", "prefijo_rama": RAMA}
    return [
        ("codex", AdaptadorCodex(**comun, ejecutable="codex")),
        ("claude-code", AdaptadorClaudeCode(**comun, ejecutable="claude")),
        ("harness", AdaptadorHarness(**comun, ejecutable="dsh")),
    ]


@pytest.mark.parametrize("nombre,adaptador", _adaptadores())
def test_el_adaptador_pide_utf8_al_leer_la_salida(nombre, adaptador):
    """Ningun adaptador puede quedar a merced de la pagina de codigos local."""
    completado = MagicMock()
    completado.stdout = '{"type":"thread.started","thread_id":"t1"}'
    completado.stderr = ""
    completado.returncode = 0

    with patch("shutil.which", return_value=f"/usr/bin/{nombre}"):
        with patch("subprocess.run", return_value=completado) as correr:
            try:
                adaptador.accionar("redactar", {"objetivo": "un README"})
            except Exception:
                # Que termine o no no importa: lo que se fija aca es COMO se
                # invoco al proceso, no que la corrida complete.
                pass

    assert correr.called, f"{nombre}: nunca llamo a subprocess.run"
    argumentos = correr.call_args.kwargs
    assert argumentos.get("encoding") == "utf-8", (
        f"{nombre} lee la salida con la codificacion del sistema: "
        "se ahoga con el primer emoji o comilla tipografica"
    )
    assert argumentos.get("errors") == "replace", (
        f"{nombre} no tolera un byte suelto: un caracter roto no puede "
        "tumbar una delegacion entera"
    )
