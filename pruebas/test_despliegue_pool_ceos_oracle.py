"""Pruebas estáticas del despliegue persistente de workers en Oracle."""

from __future__ import annotations

import os
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest


RAIZ = Path(__file__).resolve().parents[1]
DESPLIEGUE = RAIZ / "herramientas" / "despliegue"
INSTALADOR = DESPLIEGUE / "instalar_pool_ceos_oracle.sh"
EJECUTOR = DESPLIEGUE / "ejecutar_ceo_oracle.sh"
UNIDAD = DESPLIEGUE / "quantumcore-ceo-departamental@.service"
CONFIGURACION_ALIBABA = DESPLIEGUE / "opencode-alibaba-minimo.jsonc"
MIGRACION_CARRIL = RAIZ / "supabase" / "migrations" / "20260829010000_reclamo_por_carril.sql"
RETROCESO_CARRIL = RAIZ / "supabase" / "retrocesos" / "20260829010000_reclamo_por_carril_down.sql"

RUTA_GIT = shutil.which("git")
BASH_DE_GIT = (
    Path(RUTA_GIT).resolve().parent.parent / "bin" / "bash.exe"
    if RUTA_GIT
    else None
)
BASH = str(BASH_DE_GIT) if BASH_DE_GIT and BASH_DE_GIT.is_file() else shutil.which("bash")
ENTORNO_BASH = os.environ.copy()
if BASH_DE_GIT and BASH_DE_GIT.is_file():
    utilidades_git = BASH_DE_GIT.parent.parent / "usr" / "bin"
    ENTORNO_BASH["PATH"] = f"{utilidades_git}{os.pathsep}{ENTORNO_BASH['PATH']}"


@pytest.mark.skipif(BASH is None, reason="bash no está instalado")
@pytest.mark.parametrize("guion", [INSTALADOR, EJECUTOR])
def test_los_guiones_tienen_sintaxis_bash_valida(guion: Path) -> None:
    resultado = subprocess.run(
        [BASH, "-n", str(guion)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=ENTORNO_BASH,
    )
    assert resultado.returncode == 0, resultado.stderr


@pytest.mark.skipif(BASH is None, reason="bash no está instalado")
def test_la_ayuda_no_instala_ni_activa_nada() -> None:
    with tempfile.TemporaryDirectory(prefix="quantumcore-ayuda-") as temporal:
        entorno = {**ENTORNO_BASH, "HOME": temporal}
        resultado = subprocess.run(
            [BASH, str(INSTALADOR), "--ayuda"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=entorno,
        )
        assert resultado.returncode == 0, resultado.stderr
        assert "instalado e inactivo" in resultado.stdout
        assert not (Path(temporal) / ".config").exists()


@pytest.mark.skipif(BASH is None, reason="bash no está instalado")
def test_un_modelo_con_texto_de_shell_se_rechaza_antes_de_escribir() -> None:
    with tempfile.TemporaryDirectory(prefix="quantumcore-modelo-") as temporal:
        entorno = {**ENTORNO_BASH, "HOME": temporal}
        resultado = subprocess.run(
            [
                BASH,
                str(INSTALADOR),
                "--instancia", "prueba-01",
                "--departamento", "fabrica-de-agentes",
                "--carril", "liviano",
                "--modelo", "opencode/modelo;orden",
                "--perfil-opencode", "prueba",
                "--directorio-quantumcore", temporal,
                "--directorio-repositorio", temporal,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=entorno,
        )
        assert resultado.returncode != 0
        assert "modelo inválido" in resultado.stderr
        assert not (Path(temporal) / ".config").exists()


def test_la_unidad_es_persistente_pero_no_se_activa_sola() -> None:
    contenido = UNIDAD.read_text(encoding="utf-8")
    assert "Restart=always" in contenido
    assert "WantedBy=default.target" in contenido
    assert "ExecStart=%h/.local/share/quantumcore/despliegue/ejecutar_ceo_oracle.sh %i" in contenido
    assert "enable --now" not in contenido


def test_la_unidad_tiene_limites_y_apagado_ordenado() -> None:
    contenido = UNIDAD.read_text(encoding="utf-8")
    for regla in (
        "CPUQuota=200%",
        "MemoryMax=3G",
        "TasksMax=256",
        "TimeoutStopSec=45s",
        "KillSignal=SIGINT",
        "NoNewPrivileges=true",
        "PrivateTmp=true",
    ):
        assert regla in contenido


def test_cada_instancia_lee_su_configuracion_no_secreta() -> None:
    contenido = UNIDAD.read_text(encoding="utf-8")
    assert "EnvironmentFile=%h/.config/quantumcore/trabajadores/%i.env" in contenido
    instalador = INSTALADOR.read_text(encoding="utf-8")
    for campo in (
        "DEPARTAMENTO",
        "CARRIL",
        "MODELO",
        "PERFIL_OPENCODE",
        "DIRECTORIO_QUANTUMCORE",
        "DIRECTORIO_REPOSITORIO",
    ):
        assert f"imprimir_variable {campo}" in instalador
    assert "API_KEY" not in instalador
    assert "PASSWORD" not in instalador


def test_el_ejecutor_usa_opencode_explicito_y_el_loop_del_ceo() -> None:
    contenido = EJECUTOR.read_text(encoding="utf-8")
    assert "exec \"$ENTORNO_PYTHON\"" in contenido
    assert '--agente "opencode:$CARRIL"' in contenido
    assert '--modelo "$MODELO"' in contenido
    assert "--un-ciclo" not in contenido


def test_cada_worker_aisla_configuracion_y_estado_de_opencode() -> None:
    for ruta in (EJECUTOR, INSTALADOR):
        contenido = ruta.read_text(encoding="utf-8")
        for variable in (
            "XDG_CONFIG_HOME",
            "XDG_DATA_HOME",
            "XDG_STATE_HOME",
            "XDG_CACHE_HOME",
            "OPENCODE_CONFIG_DIR",
            "OPENCODE_CONFIG",
        ):
            assert f"export {variable}=" in contenido
        assert 'perfiles-opencode/$PERFIL_OPENCODE' in contenido
        assert 'opencode/auth.json' in contenido
        assert "timeout 20s opencode auth list" in contenido
        for variable in (
            "OPENCODE_DISABLE_DEFAULT_PLUGINS",
            "OPENCODE_DISABLE_PLUGINS",
            "OPENCODE_DISABLE_MCP",
            "OPENCODE_DISABLE_LSP_DOWNLOAD",
            "OPENCODE_DISABLE_CLAUDE_CODE",
        ):
            assert f"export {variable}=1" in contenido
        assert "unset OPENCODE_CONFIG_CONTENT" in contenido


def test_el_perfil_del_ceo_autoriza_opencode() -> None:
    contenido = (RAIZ / "herramientas" / "ceo_departamental.py").read_text(encoding="utf-8")
    assert '"opencode"' in contenido.split("herramientas=frozenset(", 1)[1].split(")", 1)[0]


def test_el_instalador_no_sourcea_la_configuracion_privada() -> None:
    contenido = INSTALADOR.read_text(encoding="utf-8")
    ejecutor = EJECUTOR.read_text(encoding="utf-8")
    assert "source " not in contenido
    assert "source " not in ejecutor


def test_la_unidad_no_exige_capacidades_del_gestor_de_usuario() -> None:
    contenido = UNIDAD.read_text(encoding="utf-8")
    for directiva in (
        "ProtectControlGroups=true",
        "ProtectKernelTunables=true",
        "ProtectKernelModules=true",
        "ProtectKernelLogs=true",
    ):
        assert directiva not in contenido
    assert "NoNewPrivileges=true" in contenido
    assert "ProtectSystem=strict" in contenido
    assert "ReadWritePaths=%h" in contenido


def test_activar_requiere_una_bandera_explicita() -> None:
    contenido = INSTALADOR.read_text(encoding="utf-8")
    assert "ACTIVAR=0" in contenido
    assert "if [[ $ACTIVAR -eq 1 ]]" in contenido
    assert 'systemctl --user enable --now "$UNIDAD_INSTANCIA"' in contenido
    assert 'sudo loginctl enable-linger "$USER"' in contenido


def test_una_configuracion_distinta_no_se_pisa_sin_actualizar() -> None:
    contenido = INSTALADOR.read_text(encoding="utf-8")
    assert "cmp -s" in contenido
    assert "usá --actualizar" in contenido


def test_el_reclamo_filtra_por_carril_antes_del_skip_locked() -> None:
    contenido = MIGRACION_CARRIL.read_text(encoding="utf-8").lower()
    assert "p_tipos_trabajo text[]" in contenido
    assert "instruccion_control->>'tipo_trabajo'" in contenido
    assert "= any(p_tipos_trabajo)" in contenido
    assert contenido.index("= any(p_tipos_trabajo)") < contenido.index(
        "for update of t skip locked"
    )
    assert RETROCESO_CARRIL.is_file()
    retroceso = RETROCESO_CARRIL.read_text(encoding="utf-8").lower()
    assert "drop function if exists quantumcore.reclamar_trabajo" in retroceso


def test_la_configuracion_minima_declara_los_dos_modelos_alibaba() -> None:
    configuracion = json.loads(CONFIGURACION_ALIBABA.read_text(encoding="utf-8"))
    proveedor = configuracion["provider"]["alibaba"]
    assert proveedor["npm"] == "@ai-sdk/openai-compatible"
    assert proveedor["options"]["baseURL"] == (
        "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
    )
    assert set(proveedor["models"]) == {"qwen-plus", "qwen3-coder-flash"}
    assert "apiKey" not in proveedor["options"]
    permisos = configuracion["permission"]
    assert permisos["*"] == "allow"
    for permiso in (
        "external_directory",
        "task",
        "skill",
        "webfetch",
        "websearch",
        "question",
        "doom_loop",
    ):
        assert permisos[permiso] == "deny"
