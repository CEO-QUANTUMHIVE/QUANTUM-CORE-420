"""Certifica dos o tres workers OpenCode/Alibaba en paralelo.

Este harness no toma trabajos de QuantumCore ni abre un repositorio de
producto. Crea un repositorio Git mínimo en el temporal del sistema, reparte
una sonda por worker mediante una cola local y ejecuta cada sonda en un
worktree y un perfil XDG propios. Así el smoke no carga Dominus, Trader,
Graphify, MCP, plugins ni el historial de Desktop.

La ejecución real es deliberadamente explícita: hay que indicar entre dos y
tres modelos distintos con ``--modelo alibaba/...``. Ese nombre es el ID que
OpenCode conoce en el perfil mínimo de Oracle, no una promesa de que exista en
su catálogo incorporado: los ``alibaba/qwen3-*`` requieren la configuración
personalizada que los declara. Credencial y configuración se copian desde ese
perfil a cada perfil temporal, nunca se imprimen y desaparecen al finalizar.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable
from uuid import uuid4

from nucleo.orquestacion.espacio_de_trabajo import espacio_para_rama


class ErrorDeCertificacion(RuntimeError):
    """El worker no completó la sonda mínima."""


class TiempoAgotado(ErrorDeCertificacion):
    """La sonda fue abortada porque excedió su tiempo máximo."""


@dataclass(frozen=True)
class TareaDeCertificacion:
    numero: int
    modelo: str
    testigo: str
    rama: str


@dataclass(frozen=True)
class ResultadoDeWorker:
    worker: str
    tarea: int
    modelo: str
    estado: str
    latencia_ms: int
    detalle: str
    espacio: str
    perfil: str
    espacio_limpio: bool
    perfil_limpio: bool


class ColaLocalDeCertificacion:
    """Cola mínima y segura para probar reclamos concurrentes sin base real."""

    def __init__(self, tareas: list[TareaDeCertificacion]) -> None:
        self._pendientes = deque(tareas)
        self._candado = threading.Lock()
        self._reclamadas: dict[int, str] = {}

    def reclamar(self, worker: str) -> TareaDeCertificacion | None:
        with self._candado:
            if not self._pendientes:
                return None
            tarea = self._pendientes.popleft()
            if tarea.numero in self._reclamadas:
                raise AssertionError(f"la tarea {tarea.numero} fue reclamada dos veces")
            self._reclamadas[tarea.numero] = worker
            return tarea

    @property
    def reclamadas(self) -> dict[int, str]:
        with self._candado:
            return dict(self._reclamadas)


EjecutorDeSonda = Callable[[TareaDeCertificacion, Path, dict[str, str], float], str]

VARIABLES_DE_PUREZA = {
    "OPENCODE_DISABLE_DEFAULT_PLUGINS": "1",
    "OPENCODE_DISABLE_PLUGINS": "1",
    "OPENCODE_DISABLE_MCP": "1",
    "OPENCODE_DISABLE_LSP_DOWNLOAD": "1",
    "OPENCODE_DISABLE_CLAUDE_CODE": "1",
}


def validar_modelos(modelos: list[str]) -> list[str]:
    limpios = [modelo.strip() for modelo in modelos if modelo.strip()]
    if not 2 <= len(limpios) <= 3:
        raise ValueError("la certificación exige dos o tres modelos Alibaba")
    if len(set(limpios)) != len(limpios):
        raise ValueError("cada worker debe usar un modelo distinto")
    if any(not modelo.startswith("alibaba/") for modelo in limpios):
        raise ValueError("cada modelo debe ser explícito y empezar con alibaba/")
    return limpios


def _git(raiz: Path, *argumentos: str) -> str:
    proceso = subprocess.run(
        ["git", "-C", str(raiz), *argumentos],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        check=False,
    )
    if proceso.returncode != 0:
        raise ErrorDeCertificacion(f"git_{argumentos[0]}_{proceso.returncode}")
    return proceso.stdout.strip()


def crear_repositorio_minimo(destino: Path) -> Path:
    """Crea el único contexto permitido para el smoke real."""
    destino.mkdir(parents=True, exist_ok=False)
    _git(destino, "init", "-b", "main")
    _git(destino, "config", "user.name", "Certificador QuantumCore")
    _git(destino, "config", "user.email", "certificador@quantumhive.local")
    (destino / "LEEME.md").write_text(
        "Repositorio temporal para certificar transporte. No modificar.\n",
        encoding="utf-8",
    )
    _git(destino, "add", "LEEME.md")
    _git(destino, "commit", "-m", "contexto minimo")
    return destino


def _entorno_aislado(
    perfil: Path,
    auth_json: Path | None,
    configuracion_json: Path | None,
) -> dict[str, str]:
    configuracion = perfil / "config"
    datos = perfil / "data"
    estado = perfil / "state"
    cache = perfil / "cache"
    for carpeta in (configuracion, datos, estado, cache):
        carpeta.mkdir(parents=True, exist_ok=True)

    if auth_json is not None:
        if not auth_json.is_file():
            raise ErrorDeCertificacion("no se encontró el almacén de autenticación de OpenCode")
        destino = datos / "opencode" / "auth.json"
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(auth_json, destino)
        destino.chmod(0o600)

    if configuracion_json is not None:
        if not configuracion_json.is_file():
            raise ErrorDeCertificacion("no se encontró la configuración mínima de OpenCode")
        destino_config = configuracion / "opencode" / "opencode.jsonc"
        destino_config.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(configuracion_json, destino_config)

    entorno = dict(os.environ)
    entorno.update({
        "XDG_CONFIG_HOME": str(configuracion),
        "XDG_DATA_HOME": str(datos),
        "XDG_STATE_HOME": str(estado),
        "XDG_CACHE_HOME": str(cache),
        **VARIABLES_DE_PUREZA,
    })
    # No heredar una configuración forzada del Desktop o de otra sonda.
    entorno.pop("OPENCODE_CONFIG", None)
    entorno.pop("OPENCODE_CONFIG_CONTENT", None)
    return entorno


def ejecutar_opencode(
    tarea: TareaDeCertificacion,
    espacio: Path,
    entorno: dict[str, str],
    segundos: float,
    *,
    ejecutable: str = "opencode",
) -> str:
    """Ejecuta una sonda mínima; ``subprocess.run`` aborta y espera al timeout."""
    binario = shutil.which(ejecutable)
    if binario is None:
        raise ErrorDeCertificacion("no se encontró OpenCode")
    peticion = (
        f"Respondé exactamente {tarea.testigo}. "
        "No leas archivos, no uses herramientas y no modifiques nada."
    )
    argumentos = [
        binario,
        "--pure",
        "run",
        "--format",
        "json",
        "-m",
        tarea.modelo,
        peticion,
    ]
    try:
        proceso = subprocess.run(
            argumentos,
            cwd=espacio,
            env=entorno,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            stdin=subprocess.DEVNULL,
            timeout=segundos,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise TiempoAgotado(f"abortado al superar {segundos:g} s") from error
    if proceso.returncode != 0:
        raise ErrorDeCertificacion(f"opencode_salida_{proceso.returncode}")
    if tarea.testigo not in proceso.stdout:
        raise ErrorDeCertificacion("OpenCode terminó sin devolver el testigo esperado")
    return tarea.testigo


def certificar_en_paralelo(
    modelos: list[str],
    repositorio: Path,
    *,
    auth_json: Path | None,
    segundos: float,
    configuracion_json: Path | None = None,
    ejecutor: EjecutorDeSonda | None = None,
) -> list[ResultadoDeWorker]:
    """Reparte una tarea por worker y espera a todos, incluso si uno falla."""
    modelos = validar_modelos(modelos)
    repositorio = repositorio.resolve()
    if not (repositorio / ".git").exists():
        raise ValueError("el repositorio de certificación no es Git")
    if segundos <= 0:
        raise ValueError("el tiempo máximo debe ser positivo")

    corrida = uuid4().hex[:10]
    tareas = [
        TareaDeCertificacion(
            numero=numero,
            modelo=modelo,
            testigo=f"VIVO-{corrida}-{numero}",
            rama=f"quantumcore/certificacion-alibaba-{corrida}-{numero}",
        )
        for numero, modelo in enumerate(modelos, start=1)
    ]
    cola = ColaLocalDeCertificacion(tareas)
    candado_git = threading.Lock()

    def atender(numero_worker: int) -> ResultadoDeWorker:
        worker = f"worker-{numero_worker}"
        tarea = cola.reclamar(worker)
        if tarea is None:
            raise AssertionError(f"{worker} no encontró tarea")
        inicio = time.monotonic()
        estado = "fallida"
        detalle = "sin ejecutar"
        ruta_espacio: Path | None = None
        ruta_perfil: Path | None = None
        contexto = None

        with tempfile.TemporaryDirectory(prefix=f"quantumcore-{worker}-") as temporal:
            ruta_perfil = Path(temporal)
            try:
                entorno = _entorno_aislado(ruta_perfil, auth_json, configuracion_json)
                # Git actualiza metadatos compartidos al agregar y retirar un
                # worktree. Sólo esos dos instantes se serializan; el modelo
                # trabaja en paralelo con todos los demás.
                with candado_git:
                    contexto = espacio_para_rama(repositorio, tarea.rama)
                    ruta_espacio = contexto.__enter__()
                try:
                    llamada = ejecutor or ejecutar_opencode
                    detalle = llamada(tarea, ruta_espacio, entorno, segundos)
                    estado = "completada"
                except (TiempoAgotado, TimeoutError, subprocess.TimeoutExpired) as error:
                    estado = "timeout"
                    detalle = str(error) or "tiempo máximo agotado; proceso abortado"
                except Exception as error:  # noqa: BLE001 - un worker no bloquea a los otros
                    estado = "fallida"
                    detalle = str(error).replace("\n", " ")[:240] or type(error).__name__
                finally:
                    with candado_git:
                        contexto.__exit__(None, None, None)
                    contexto = None
            except Exception as error:  # falla al preparar perfil/worktree
                estado = "fallida"
                detalle = str(error).replace("\n", " ")[:240] or type(error).__name__
                if contexto is not None:
                    with candado_git:
                        contexto.__exit__(None, None, None)

        espacio_texto = str(ruta_espacio or "")
        perfil_texto = str(ruta_perfil or "")
        return ResultadoDeWorker(
            worker=worker,
            tarea=tarea.numero,
            modelo=tarea.modelo,
            estado=estado,
            latencia_ms=int((time.monotonic() - inicio) * 1000),
            detalle=detalle,
            espacio=espacio_texto,
            perfil=perfil_texto,
            espacio_limpio=bool(ruta_espacio) and not ruta_espacio.exists(),
            perfil_limpio=bool(ruta_perfil) and not ruta_perfil.exists(),
        )

    resultados: list[ResultadoDeWorker] = []
    with ThreadPoolExecutor(max_workers=len(modelos)) as grupo:
        futuros = [grupo.submit(atender, numero) for numero in range(1, len(modelos) + 1)]
        for futuro in as_completed(futuros):
            resultados.append(futuro.result())

    if len(cola.reclamadas) != len(modelos):
        raise AssertionError("no todas las tareas fueron reclamadas")
    resultados.sort(key=lambda resultado: resultado.tarea)
    return resultados


def ejecutar_smoke_controlado(
    modelos: list[str],
    *,
    auth_json: Path | None,
    segundos: float,
    configuracion_json: Path | None = None,
) -> list[ResultadoDeWorker]:
    """Smoke real aislado: el repositorio completo desaparece al terminar."""
    modelos = validar_modelos(modelos)
    if any(modelo.startswith("alibaba/qwen3-") for modelo in modelos) and configuracion_json is None:
        raise ValueError(
            "los modelos alibaba/qwen3-* deben estar declarados en el perfil "
            "mínimo: indicá --configuracion-json"
        )
    with tempfile.TemporaryDirectory(prefix="quantumcore-smoke-alibaba-") as temporal:
        repositorio = crear_repositorio_minimo(Path(temporal) / "repo-minimo")
        return certificar_en_paralelo(
            modelos,
            repositorio,
            auth_json=auth_json,
            segundos=segundos,
            configuracion_json=configuracion_json,
        )


def argumentos() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Certifica 2-3 workers OpenCode/Alibaba aislados y paralelos."
    )
    parser.add_argument(
        "--modelo",
        action="append",
        required=True,
        help="Modelo explícito de OpenCode, por ejemplo alibaba/qwen3-coder-flash",
    )
    parser.add_argument(
        "--auth-json",
        type=Path,
        required=True,
        help=(
            "Auth del perfil mínimo de Oracle; no usar por defecto el perfil "
            "global de Desktop"
        ),
    )
    parser.add_argument(
        "--configuracion-json",
        type=Path,
        help="opencode.jsonc mínimo que declara los IDs Alibaba personalizados",
    )
    parser.add_argument("--segundos", type=float, default=90.0)
    parser.add_argument("--salida", type=Path, help="JSON sanitizado opcional")
    return parser.parse_args()


def main() -> int:
    args = argumentos()
    resultados = ejecutar_smoke_controlado(
        args.modelo,
        auth_json=args.auth_json,
        segundos=args.segundos,
        configuracion_json=args.configuracion_json,
    )
    datos = [asdict(resultado) for resultado in resultados]
    if args.salida:
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        args.salida.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    for resultado in resultados:
        print(
            f"{resultado.worker} {resultado.modelo}: {resultado.estado} "
            f"({resultado.latencia_ms} ms, limpieza="
            f"{resultado.espacio_limpio and resultado.perfil_limpio})"
        )
    return 0 if all(resultado.estado == "completada" for resultado in resultados) else 1


if __name__ == "__main__":
    raise SystemExit(main())
