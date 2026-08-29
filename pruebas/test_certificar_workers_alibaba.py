from __future__ import annotations

import json
import subprocess
import threading
import time
from pathlib import Path
from unittest.mock import patch

import pytest

from herramientas.certificar_workers_alibaba import (
    ErrorDeCertificacion,
    TareaDeCertificacion,
    TiempoAgotado,
    certificar_en_paralelo,
    crear_repositorio_minimo,
    ejecutar_opencode,
    ejecutar_smoke_controlado,
    validar_modelos,
)


MODELOS = [
    "alibaba/qwen3-coder-flash",
    "alibaba/qwen-coder-plus",
    "alibaba/deepseek-v3.2",
]


def git(raiz: Path, *argumentos: str) -> str:
    proceso = subprocess.run(
        ["git", "-C", str(raiz), *argumentos],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return proceso.stdout.strip()


@pytest.fixture
def repositorio(tmp_path: Path) -> Path:
    return crear_repositorio_minimo(tmp_path / "repo-minimo")


def test_tres_workers_reclaman_distinto_y_ejecutan_en_paralelo(
    repositorio: Path,
    tmp_path: Path,
) -> None:
    auth = tmp_path / "auth.json"
    auth.write_text(json.dumps({"alibaba": {"key": "secreto-de-prueba"}}), encoding="utf-8")
    configuracion = tmp_path / "opencode.jsonc"
    configuracion.write_text('{"provider": {"alibaba": {}}}', encoding="utf-8")
    todos_activos = threading.Event()
    candado = threading.Lock()
    activos = 0
    maximo_activos = 0
    vistos: list[tuple[int, str, str, str]] = []

    def sonda(tarea, espacio, entorno, segundos):
        nonlocal activos, maximo_activos
        assert segundos == 5
        with candado:
            activos += 1
            maximo_activos = max(maximo_activos, activos)
            vistos.append((tarea.numero, tarea.modelo, str(espacio), entorno["XDG_DATA_HOME"]))
            assert entorno["OPENCODE_DISABLE_DEFAULT_PLUGINS"] == "1"
            assert entorno["OPENCODE_DISABLE_MCP"] == "1"
            assert entorno["OPENCODE_DISABLE_LSP_DOWNLOAD"] == "1"
            assert entorno["OPENCODE_DISABLE_CLAUDE_CODE"] == "1"
            config_copiada = Path(entorno["XDG_CONFIG_HOME"]) / "opencode" / "opencode.jsonc"
            assert config_copiada.read_text(encoding="utf-8") == configuracion.read_text(encoding="utf-8")
            if activos == 3:
                todos_activos.set()
        assert todos_activos.wait(timeout=20), "los tres workers no llegaron a ejecutarse juntos"
        time.sleep(0.03)
        with candado:
            activos -= 1
        return tarea.testigo

    resultados = certificar_en_paralelo(
        MODELOS,
        repositorio,
        auth_json=auth,
        segundos=5,
        configuracion_json=configuracion,
        ejecutor=sonda,
    )

    assert [resultado.estado for resultado in resultados] == ["completada"] * 3, resultados
    assert [resultado.tarea for resultado in resultados] == [1, 2, 3]
    assert {resultado.modelo for resultado in resultados} == set(MODELOS)
    assert maximo_activos == 3, "los workers se ejecutaron en cola, no en paralelo"
    assert len({espacio for _, _, espacio, _ in vistos}) == 3
    assert len({perfil for _, _, _, perfil in vistos}) == 3
    assert all(resultado.espacio_limpio and resultado.perfil_limpio for resultado in resultados)
    assert len(git(repositorio, "worktree", "list", "--porcelain").split("worktree ")) == 2


def test_timeout_y_falla_no_bloquean_al_worker_sano(
    repositorio: Path,
) -> None:
    barrera = threading.Barrier(3)

    def sonda(tarea, *_):
        barrera.wait(timeout=20)
        if tarea.numero == 1:
            raise TiempoAgotado("abortado por timeout")
        if tarea.numero == 2:
            raise RuntimeError("fallo aislado")
        return tarea.testigo

    resultados = certificar_en_paralelo(
        MODELOS,
        repositorio,
        auth_json=None,
        segundos=1,
        ejecutor=sonda,
    )

    assert [resultado.estado for resultado in resultados] == ["timeout", "fallida", "completada"]
    assert "abortado" in resultados[0].detalle
    assert all(resultado.espacio_limpio and resultado.perfil_limpio for resultado in resultados)


def test_opencode_recibe_el_modelo_explicito_y_aborta_al_timeout(tmp_path: Path) -> None:
    tarea = TareaDeCertificacion(
        numero=1,
        modelo="alibaba/qwen3-coder-flash",
        testigo="VIVO-prueba-1",
        rama="quantumcore/certificacion-prueba",
    )
    with patch("shutil.which", return_value="/usr/bin/opencode"), patch(
        "subprocess.run",
        side_effect=subprocess.TimeoutExpired("opencode", 2),
    ) as correr:
        with pytest.raises(TiempoAgotado, match="abortado"):
            ejecutar_opencode(tarea, tmp_path, {}, 2)

    argumentos = correr.call_args.args[0]
    assert argumentos[1:3] == ["--pure", "run"]
    assert argumentos[argumentos.index("-m") + 1] == tarea.modelo
    assert correr.call_args.kwargs["timeout"] == 2
    assert correr.call_args.kwargs["cwd"] == tmp_path


def test_un_exito_exige_el_testigo_y_no_una_salida_cualquiera(tmp_path: Path) -> None:
    tarea = TareaDeCertificacion(
        numero=1,
        modelo="alibaba/qwen-plus",
        testigo="VIVO-controlado",
        rama="quantumcore/certificacion-prueba",
    )
    proceso = subprocess.CompletedProcess([], 0, stdout='{"text":"otra cosa"}', stderr="")
    with patch("shutil.which", return_value="/usr/bin/opencode"), patch(
        "subprocess.run", return_value=proceso
    ):
        with pytest.raises(ErrorDeCertificacion, match="testigo"):
            ejecutar_opencode(tarea, tmp_path, {}, 2)


def test_qwen3_real_exige_la_configuracion_custom(tmp_path: Path) -> None:
    auth = tmp_path / "auth.json"
    auth.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="perfil mínimo"):
        ejecutar_smoke_controlado(
            ["alibaba/qwen3-coder-flash", "alibaba/qwen3-coder-plus"],
            auth_json=auth,
            segundos=1,
        )


@pytest.mark.parametrize(
    "modelos",
    [
        ["alibaba/uno"],
        ["alibaba/uno", "alibaba/dos", "alibaba/tres", "alibaba/cuatro"],
        ["alibaba/uno", "alibaba/uno"],
        ["alibaba/uno", "openrouter/dos"],
    ],
)
def test_rechaza_un_pool_ambiguo_o_que_no_sea_alibaba(modelos: list[str]) -> None:
    with pytest.raises(ValueError):
        validar_modelos(modelos)


@pytest.mark.skipif(
    not bool(__import__("os").environ.get("QUANTUMCORE_SMOKE_ALIBABA")),
    reason="smoke real opt-in; usa OpenCode y la cuenta Alibaba configurada",
)
def test_smoke_real_controlado_fuera_de_los_repositorios_de_producto() -> None:
    import os

    modelos = [
        modelo.strip()
        for modelo in os.environ["QUANTUMCORE_SMOKE_ALIBABA_MODELOS"].split(",")
        if modelo.strip()
    ]
    auth = Path(os.environ["QUANTUMCORE_SMOKE_OPENCODE_AUTH"])
    configuracion = Path(os.environ["QUANTUMCORE_SMOKE_OPENCODE_CONFIG"])
    resultados = ejecutar_smoke_controlado(
        modelos,
        auth_json=auth,
        segundos=90,
        configuracion_json=configuracion,
    )
    assert all(resultado.estado == "completada" for resultado in resultados)
    assert len({resultado.espacio for resultado in resultados}) == len(modelos)
    assert len({resultado.perfil for resultado in resultados}) == len(modelos)
    assert all(resultado.espacio_limpio and resultado.perfil_limpio for resultado in resultados)
