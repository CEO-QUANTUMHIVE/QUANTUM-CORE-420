"""OpenCode como cuarta clase de agente.

OpenCode es un CLI de código, no un proveedor de modelos: entra por el mismo
lugar que `claude-code` y `codex`, no por el enrutador de `nucleo/proveedores/`.
Lo que aporta es su propio catálogo de modelos gratis -`opencode/*-free`- y
los de `opencode-go/*`, que se eligen con `-m proveedor/modelo`.

Hereda las tres lecciones que costaron esta sesión, y por eso las pruebas las
fijan explícitamente:

1. La salida se lee como UTF-8. Sin eso, el primer emoji tumba la delegación
   con un error que no nombra la codificación.
2. El trabajo corre en un espacio propio de su rama, no sobre el árbol del
   usuario. Pedirle la rama en el prompt no alcanza: hay que dársela puesta.
3. Si no dejó commit, la acción no puede decir que completó.

`AdaptadorOpenCode` -sin sufijo- ya existe y es otra cosa: el cliente HTTP
del contrato de departamentos. Éste se llama `AdaptadorOpenCodeCLI` para que
no se confundan.
"""

from __future__ import annotations

import json
import os
import sys
from unittest.mock import MagicMock, patch

import pytest

from nucleo.orquestacion.adaptador_opencode_cli import AdaptadorOpenCodeCLI

DEPARTAMENTO = "11111111-1111-4111-8111-111111111111"
RAMA = "quantumcore/una-rama"
MODULO = "nucleo.orquestacion.adaptador_opencode_cli"


def _adaptador(**extra):
    return AdaptadorOpenCodeCLI(
        departamento_id=DEPARTAMENTO, directorio=".",
        prefijo_rama="quantumcore/", **extra,
    )


class _EspacioFalso:
    def __init__(self, ruta="/tmp/espacio"):
        self.ruta = ruta

    def __enter__(self):
        return self.ruta

    def __exit__(self, *_):
        return False


def _proceso(salida: str = "", codigo: int = 0):
    p = MagicMock()
    p.stdout = salida
    p.stderr = ""
    p.returncode = codigo
    return p


# ── Contrato de departamento ──────────────────────────────────────────────

def test_se_describe_como_agente_de_suscripcion():
    d = _adaptador().describir()
    assert d["agente"] == "opencode"
    assert "accionar" in d["capacidades"]


def test_el_modelo_elegido_viaja_al_cli():
    """El catálogo gratis de OpenCode se elige con -m proveedor/modelo."""
    with patch("shutil.which", return_value="/usr/bin/opencode"), \
         patch("subprocess.run", return_value=_proceso('{"text":"listo"}')) as correr:
        _adaptador(modelo="opencode/nemotron-3-ultra-free").consultar("memoria", {})
    argumentos = correr.call_args[0][0]
    assert "-m" in argumentos
    assert argumentos[argumentos.index("-m") + 1] == "opencode/nemotron-3-ultra-free"


def test_envia_la_peticion_completa_por_stdin_sin_shell():
    peticion = "primera línea\nsegunda línea\ntercera línea con & | %"
    with patch("shutil.which", return_value="/usr/bin/opencode"), \
         patch("subprocess.run", return_value=_proceso('{"text":"listo"}')) as correr:
        _adaptador(modelo="azure/gpt-oss-120b")._ejecutar(peticion)

    argumentos = correr.call_args.args[0]
    opciones = correr.call_args.kwargs
    assert peticion not in argumentos
    assert opciones["input"] == peticion
    assert opciones.get("shell", False) is False
    assert argumentos[argumentos.index("-m") + 1] == "azure/gpt-oss-120b"


@pytest.mark.skipif(os.name != "nt", reason="regresión específica del shim .cmd de npm")
def test_el_shim_cmd_recibe_un_prompt_multilinea_completo_por_stdin(tmp_path):
    capturador = tmp_path / "capturar.py"
    capturador.write_text(
        "import json, sys\n"
        "entrada = sys.stdin.buffer.read().decode('utf-8')\n"
        "captura = {'argumentos': sys.argv[1:], 'stdin': entrada}\n"
        "print(json.dumps({'text': json.dumps(captura, ensure_ascii=False)}))\n",
        encoding="utf-8",
    )
    shim = tmp_path / "opencode.cmd"
    shim.write_text(
        f'@ECHO OFF\n"{sys.executable}" "%~dp0capturar.py" %*\n',
        encoding="utf-8",
    )
    peticion = "primera línea\nsegunda línea\ntercera línea con & | %"

    with patch("shutil.which", return_value=str(shim)):
        resultado = _adaptador(modelo="azure/gpt-oss-120b")._ejecutar(peticion)

    captura = json.loads(resultado["resultado"])
    assert captura["stdin"].splitlines() == peticion.splitlines()
    assert peticion not in captura["argumentos"]
    assert captura["argumentos"][captura["argumentos"].index("-m") + 1] == (
        "azure/gpt-oss-120b"
    )


def test_pide_la_salida_en_json():
    with patch("shutil.which", return_value="/usr/bin/opencode"), \
         patch("subprocess.run", return_value=_proceso('{"text":"listo"}')) as correr:
        _adaptador().consultar("memoria", {})
    argumentos = correr.call_args[0][0]
    assert "--format" in argumentos
    assert argumentos[argumentos.index("--format") + 1] == "json"


def test_ejecuta_en_modo_puro():
    with patch("shutil.which", return_value="/usr/bin/opencode"), \
         patch("subprocess.run", return_value=_proceso('{"text":"listo"}')) as correr:
        _adaptador().consultar("memoria", {})
    argumentos = correr.call_args[0][0]
    assert argumentos[1:3] == ["--pure", "run"]


def test_usa_el_agente_build_para_poder_escribir():
    with patch("shutil.which", return_value="/usr/bin/opencode"), \
         patch("subprocess.run", return_value=_proceso('{"text":"listo"}')) as correr:
        _adaptador().consultar("memoria", {})
    argumentos = correr.call_args[0][0]
    assert argumentos[argumentos.index("--agent") + 1] == "build"


def test_pasa_el_worktree_como_directorio_explicito():
    with patch("shutil.which", return_value="/usr/bin/opencode"), \
         patch("subprocess.run", return_value=_proceso('{"text":"listo"}')) as correr:
        _adaptador().consultar("memoria", {})
    argumentos = correr.call_args[0][0]
    assert argumentos[argumentos.index("--dir") + 1] == "."


def test_pasa_el_worktree_de_la_rama_al_cli():
    with patch(f"{MODULO}.espacio_para_rama", return_value=_EspacioFalso("/tmp/wt")), \
         patch(f"{MODULO}.huella_actual", return_value="base123"), \
         patch(f"{MODULO}.confirmar_o_reconocer_commit", return_value="abc1234"), \
         patch("shutil.which", return_value="/usr/bin/opencode"), \
         patch("subprocess.run", return_value=_proceso('{"text":"listo"}')) as correr:
        _adaptador().accionar("escribir", {"rama": RAMA, "titulo": "T"})
    argumentos = correr.call_args[0][0]
    assert argumentos[argumentos.index("--dir") + 1] == "/tmp/wt"


# ── Las tres lecciones de la sesión ───────────────────────────────────────

def test_lee_la_salida_como_utf8():
    with patch("shutil.which", return_value="/usr/bin/opencode"), \
         patch("subprocess.run", return_value=_proceso('{"text":"ok"}')) as correr:
        _adaptador().consultar("x", {})
    assert correr.call_args.kwargs.get("encoding") == "utf-8"
    assert correr.call_args.kwargs.get("errors") == "replace"


def test_trabaja_en_el_espacio_de_su_rama():
    with patch(f"{MODULO}.espacio_para_rama", return_value=_EspacioFalso("/tmp/wt")) as espacio, \
         patch(f"{MODULO}.huella_actual", return_value="base123"), \
         patch(f"{MODULO}.confirmar_o_reconocer_commit", return_value="abc1234"), \
         patch("shutil.which", return_value="/usr/bin/opencode"), \
         patch("subprocess.run", return_value=_proceso('{"text":"ok"}')) as correr:
        salida = _adaptador().accionar("escribir", {"rama": RAMA, "titulo": "T"})
    espacio.assert_called_once()
    assert correr.call_args.kwargs.get("cwd") == "/tmp/wt"
    assert salida["commit"] == "abc1234"


def test_sin_commit_no_dice_que_completo():
    with patch(f"{MODULO}.espacio_para_rama", return_value=_EspacioFalso()), \
         patch(f"{MODULO}.huella_actual", return_value="base123"), \
         patch(f"{MODULO}.confirmar_o_reconocer_commit", return_value=None), \
         patch("shutil.which", return_value="/usr/bin/opencode"), \
         patch("subprocess.run", return_value=_proceso('{"text":"ok"}')):
        salida = _adaptador().accionar("escribir", {"rama": RAMA})
    assert salida["estado"] == "fallida"
    assert "sin_cambios" in salida["resultado"]


# ── Fallas ────────────────────────────────────────────────────────────────

def test_si_no_esta_instalado_lo_dice_claro():
    from nucleo.orquestacion.adaptador_opencode_cli import ErrorDeAgente
    with patch("shutil.which", return_value=None):
        with pytest.raises(ErrorDeAgente, match="opencode"):
            _adaptador().consultar("x", {})


def test_una_salida_ilegible_no_pasa_por_exito():
    from nucleo.orquestacion.adaptador_opencode_cli import ErrorDeAgente
    with patch("shutil.which", return_value="/usr/bin/opencode"), \
         patch("subprocess.run", return_value=_proceso("esto no es json", codigo=1)):
        with pytest.raises(ErrorDeAgente):
            _adaptador().consultar("x", {})


def test_resume_texto_tokens_costo_y_modelo_del_jsonl():
    salida_jsonl = "\n".join([
        json.dumps({"type": "step_start", "sessionID": "ses_1", "part": {"type": "step-start"}}),
        json.dumps({
            "type": "text",
            "sessionID": "ses_1",
            "part": {"type": "text", "text": "archivo creado"},
        }),
        json.dumps({
            "type": "step_finish",
            "sessionID": "ses_1",
            "part": {
                "type": "step-finish",
                "tokens": {
                    "input": 298,
                    "output": 27,
                    "reasoning": 0,
                    "cache": {"read": 6784, "write": 0},
                },
                "cost": 0.0001516,
            },
        }),
    ])
    with patch("shutil.which", return_value="/usr/bin/opencode"), \
         patch("subprocess.run", return_value=_proceso(salida_jsonl)):
        resultado = _adaptador(modelo="alibaba/qwen-plus").consultar("x", {})
    assert resultado["resultado"] == "archivo creado"
    assert resultado["sesion_id"] == "ses_1"
    assert resultado["tokens_entrada"] == 7082
    assert resultado["tokens_salida"] == 27
    assert resultado["costo_usd"] == pytest.approx(0.0001516)
    assert resultado["modelo"] == "alibaba/qwen-plus"
    assert resultado["proveedor"] == "alibaba"
    assert resultado["segundos"] >= 1
