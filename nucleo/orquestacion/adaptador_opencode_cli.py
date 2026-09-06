"""Adaptador de OpenCode (la CLI) como agente de un departamento.

Cuarta clase de agente, junto a `claude-code`, `codex` y `harness`. Como
ellos, ejecuta comandos en un repositorio y no pasa por el enrutador de
`nucleo/proveedores/`: ese router habla con claves de API, éste con una CLI.

Lo que aporta de propio es su catálogo: `opencode/*-free` -nemotron-3-ultra,
hy3, mimo, muse-spark- y `opencode-go/*` -kimi-k3, glm-5.3, deepseek-v4-pro,
grok-4.6-. Se elige con `-m proveedor/modelo`; sin `-m` usa el que tenga
configurado la sesión.

No confundir con `AdaptadorOpenCode` -sin sufijo-, que es el cliente HTTP del
contrato de departamentos y no tiene nada que ver con esta CLI.

Nace con las tres lecciones del 27/08 ya incorporadas: lee la salida como
UTF-8, trabaja en un espacio propio de su rama, y no informa «completada» si
el agente no dejó un commit.
"""

from __future__ import annotations

import json
import math
import shutil
import subprocess
import time
from dataclasses import dataclass
from typing import Any

from .espacio_de_trabajo import (
    confirmar_o_reconocer_commit,
    espacio_para_rama,
    huella_actual,
    rama_del_control,
    titulo_del_control,
)
from .peticion_de_agente import armar_consulta, armar_peticion

TIEMPO_LIMITE_POR_DEFECTO = 1800  # media hora


class ErrorDeAgente(RuntimeError):
    """El agente no pudo ejecutarse o devolvió algo que no se entiende."""


@dataclass(frozen=True)
class AdaptadorOpenCodeCLI:
    """Invoca `opencode run` en modo no interactivo dentro de un repositorio."""

    departamento_id: str
    directorio: str
    prefijo_rama: str
    modelo: str | None = None
    tiempo_limite: int = TIEMPO_LIMITE_POR_DEFECTO
    ejecutable: str = "opencode"
    autor: tuple[str, str] = ("QuantumCore", "ceo@quantumhive.com.ar")

    # ── Contrato de departamento ──────────────────────────────────────────

    def describir(self) -> dict[str, Any]:
        return {
            "departamento_id": self.departamento_id,
            "agente": "opencode",
            "modelo": self.modelo,
            "directorio": self.directorio,
            "prefijo_rama": self.prefijo_rama,
            "capacidades": ["describir", "consultar", "accionar"],
            "facturacion": "suscripcion",
        }

    def consultar(self, recurso: str, parametros: dict[str, Any]) -> dict[str, Any]:
        peticion = (
            f"{armar_consulta(recurso, parametros)}\n\n"
            "Respondé con los hechos que encuentres. No modifiques nada."
        )
        return self._ejecutar(peticion)

    def accionar(self, accion: str, control: dict[str, Any]) -> dict[str, Any]:
        """Pide una acción al agente dentro de un espacio propio de su rama."""
        peticion = armar_peticion(accion, control, self.prefijo_rama)
        rama = rama_del_control(control)
        if not rama:
            return self._ejecutar(peticion)

        with espacio_para_rama(self.directorio, rama) as espacio:
            cabeza_inicial = huella_actual(espacio)
            salida = self._ejecutar(peticion, directorio=str(espacio))
            huella = confirmar_o_reconocer_commit(
                espacio,
                cabeza_inicial,
                titulo_del_control(control, accion),
                self.autor,
            )
            if huella is None and salida.get("estado") == "completada":
                salida = {
                    **salida,
                    "estado": "fallida",
                    "resultado": f"sin_cambios: el agente no dejó nada escrito en «{rama}»",
                }
            return {**salida, "rama": rama, "commit": huella}

    # ── Interno ───────────────────────────────────────────────────────────

    def _ejecutar(self, peticion: str, directorio: str | None = None) -> dict[str, Any]:
        # El espacio de la rama cuando lo hay; el repositorio si no.
        donde = directorio or self.directorio

        # Igual que con Codex: en Windows npm deja un shim `.cmd`, y
        # `subprocess.run` sin shell no prueba PATHEXT. `shutil.which` sí,
        # y sin exponer la petición a un intérprete de comandos.
        ejecutable = shutil.which(self.ejecutable)
        if ejecutable is None:
            raise ErrorDeAgente(f"no se encontró el ejecutable «{self.ejecutable}»")

        # ``--pure`` evita que una tarea departamental cargue instrucciones,
        # plugins o MCP heredados del checkout. El servicio de Oracle además
        # fija un perfil XDG mínimo; ambas barreras son deliberadas.
        argumentos = [
            ejecutable,
            "--pure",
            "run",
            "--agent",
            "build",
            "--dir",
            donde,
            "--format",
            "json",
        ]
        if self.modelo:
            argumentos += ["-m", self.modelo]

        inicio = time.monotonic()
        try:
            proceso = subprocess.run(
                argumentos,
                cwd=donde,
                capture_output=True,
                text=True,
                # Ver `adaptador_codex.py`: sin esto, el primer emoji que
                # escriba el agente tumba la delegación con un error que no
                # nombra la codificación.
                encoding="utf-8",
                errors="replace",
                timeout=self.tiempo_limite,
                # OpenCode acepta la petición por stdin. Es necesario en
                # Windows: el shim npm `.cmd` vuelve a interpretar los
                # argumentos y corta un texto multilínea en el primer salto.
                # Así el contenido no confiable tampoco pasa por el shell.
                input=peticion,
            )
        except subprocess.TimeoutExpired as error:
            raise ErrorDeAgente(f"el agente superó {self.tiempo_limite} s") from error
        except FileNotFoundError as error:
            raise ErrorDeAgente(f"no se encontró el ejecutable «{self.ejecutable}»") from error

        datos = self._leer_salida(proceso.stdout)
        if datos is None:
            detalle = (proceso.stderr or proceso.stdout or "sin detalle").strip()[:500]
            raise ErrorDeAgente(f"opencode_salida_{proceso.returncode}: {detalle}")

        texto = self._texto_de(datos)
        return {
            "estado": "fallida" if proceso.returncode != 0 else "completada",
            "resultado": texto,
            "sesion_id": datos.get("sessionID") or datos.get("session_id"),
            "costo_usd": float(datos.get("costo_usd") or 0.0),
            "tokens_entrada": int(datos.get("tokens_entrada") or 0),
            "tokens_salida": int(datos.get("tokens_salida") or 0),
            "modelo": self.modelo,
            "proveedor": self.modelo.split("/", 1)[0]
            if self.modelo and "/" in self.modelo
            else None,
            "segundos": max(1, math.ceil(time.monotonic() - inicio)),
            "turnos": 1,
        }

    @staticmethod
    def _leer_salida(salida: str) -> dict[str, Any] | None:
        """Resume el flujo JSONL sin perder texto, tokens ni costo."""
        if not salida:
            return None
        eventos: list[dict[str, Any]] = []
        try:
            entero = json.loads(salida)
            if isinstance(entero, dict):
                eventos.append(entero)
        except json.JSONDecodeError:
            pass
        if not eventos:
            for linea in salida.splitlines():
                linea = linea.strip()
                if not linea.startswith("{"):
                    continue
                try:
                    objeto = json.loads(linea)
                except json.JSONDecodeError:
                    continue
                if isinstance(objeto, dict):
                    eventos.append(objeto)
        if not eventos:
            return None

        textos: list[str] = []
        tokens_entrada = 0
        tokens_salida = 0
        costo_usd = 0.0
        sesion_id = None
        for evento in eventos:
            sesion_id = evento.get("sessionID") or evento.get("session_id") or sesion_id
            parte = evento.get("part")
            if not isinstance(parte, dict):
                parte = evento
            texto = parte.get("text")
            if isinstance(texto, str) and texto.strip():
                textos.append(texto.strip())
            if parte.get("type") != "step-finish":
                continue
            tokens = parte.get("tokens")
            if isinstance(tokens, dict):
                cache = tokens.get("cache")
                if not isinstance(cache, dict):
                    cache = {}
                tokens_entrada += int(tokens.get("input") or 0)
                tokens_entrada += int(cache.get("read") or 0)
                tokens_entrada += int(cache.get("write") or 0)
                tokens_salida += int(tokens.get("output") or 0)
            costo_usd += float(parte.get("cost") or 0.0)

        ultimo = dict(eventos[-1])
        if textos:
            ultimo["text"] = "\n".join(textos)
        ultimo["sessionID"] = sesion_id
        ultimo["tokens_entrada"] = tokens_entrada
        ultimo["tokens_salida"] = tokens_salida
        ultimo["costo_usd"] = costo_usd
        return ultimo

    @staticmethod
    def _texto_de(datos: dict[str, Any]) -> str:
        for clave in ("text", "result", "message", "content", "output"):
            valor = datos.get(clave)
            if isinstance(valor, str) and valor.strip():
                return valor
        return json.dumps(datos, ensure_ascii=False)[:2000]
