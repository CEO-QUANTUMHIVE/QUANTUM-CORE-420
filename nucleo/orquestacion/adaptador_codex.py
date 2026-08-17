"""Adaptador de Codex (la CLI de OpenAI) como CEO o agente de un departamento.

Codex corre con la suscripción de ChatGPT que ya tenga logueada la máquina
—no con la API facturada por token—, igual que `AdaptadorClaudeCode` corre con
la suscripción de Anthropic. Ninguno de los dos pasa por el enrutador de
`nucleo/proveedores/`: ese router habla con claves de API; éstos hablan con
una CLI que ya inició sesión.

Verificado contra el binario real, no contra su documentación: `codex exec
--json` imprime un evento JSON por línea en stdout —nunca texto suelto ahí,
el aviso de «Reading additional input from stdin…» sale por stderr—. Un turno
que falla —se probó agotando la cuota real— también imprime JSON válido y
sale con código de proceso distinto de cero; por eso acá un `returncode != 0`
no basta para levantar una excepción: primero se intenta leer el evento de
error, y sólo si no hay JSON legible se trata como una falla del proceso.

Multicuenta: `CODEX_HOME` redirige toda la sesión logueada a otra carpeta —
confirmado corriendo `codex login status` contra un `CODEX_HOME` vacío, que
respondió «Not logged in» en vez de mezclarse con la cuenta por defecto—. Con
eso, cada departamento puede tener su propia cuenta de ChatGPT sin pisar la
de otro.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .peticion_de_agente import armar_consulta, armar_peticion

TIEMPO_LIMITE_POR_DEFECTO = 1800  # media hora

# Eventos que marcan que el turno no llegó a un resultado. Confirmados de
# verdad contra la CLI: agotar la cuota real produjo ambos, en ese orden.
TIPOS_DE_EVENTO_DE_FALLA = frozenset({"error", "turn.failed"})


class ErrorDeAgente(RuntimeError):
    """El agente no pudo ejecutarse o devolvió algo que no se entiende."""


@dataclass(frozen=True)
class AdaptadorCodex:
    """Invoca Codex en modo no interactivo (`codex exec`) dentro de un repositorio."""

    departamento_id: str
    directorio: str
    prefijo_rama: str
    modelo: str | None = None
    directorio_config: str | None = None  # CODEX_HOME: qué cuenta de ChatGPT usar
    tiempo_limite: int = TIEMPO_LIMITE_POR_DEFECTO
    ejecutable: str = "codex"

    # ── Contrato de departamento ──────────────────────────────────────────

    def describir(self) -> dict[str, Any]:
        return {
            "departamento_id": self.departamento_id,
            "agente": "codex",
            "modelo": self.modelo,
            "directorio": self.directorio,
            "prefijo_rama": self.prefijo_rama,
            "capacidades": ["describir", "consultar", "accionar"],
            "facturacion": "suscripcion",
        }

    def consultar(self, recurso: str, parametros: dict[str, Any]) -> dict[str, Any]:
        """Lee sin modificar. Corre en sandbox de sólo lectura."""
        peticion = (
            f"{armar_consulta(recurso, parametros)}\n\n"
            "Respondé con los hechos que encuentres. No modifiques nada."
        )
        return self._ejecutar(peticion, sandbox="read-only", aprobar_solo=False)

    def accionar(self, accion: str, control: dict[str, Any]) -> dict[str, Any]:
        """Pide una acción al agente dentro de su repositorio."""
        peticion = armar_peticion(accion, control, self.prefijo_rama)
        return self._ejecutar(peticion, sandbox="workspace-write", aprobar_solo=True)

    # ── Interno ───────────────────────────────────────────────────────────

    def _ejecutar(self, peticion: str, sandbox: str, aprobar_solo: bool) -> dict[str, Any]:
        # En Windows, `npm install -g` deja un shim `.cmd`, no un `.exe`
        # llamado tal cual «codex». `subprocess.run(["codex", ...])` sin
        # shell no lo encuentra —CreateProcess no prueba PATHEXT como sí
        # hace una shell—, y usar `shell=True` queda descartado: el texto no
        # confiable de la petición pasaría por un intérprete de comandos.
        # `shutil.which` sí resuelve la extensión correcta sin necesitar
        # shell. Verificado contra la instalación real.
        ejecutable = shutil.which(self.ejecutable)
        if ejecutable is None:
            raise ErrorDeAgente(f"no se encontró el ejecutable «{self.ejecutable}»")

        with tempfile.TemporaryDirectory(prefix="quantumcore-codex-") as carpeta_temporal:
            archivo_salida = str(Path(carpeta_temporal) / "ultimo_mensaje.txt")

            argumentos = [
                ejecutable, "exec",
                "--json",
                "--skip-git-repo-check",
                "-C", self.directorio,
                "-o", archivo_salida,
            ]
            if aprobar_solo:
                # `--approve-for-me` fija por su cuenta el sandbox de
                # escritura y **rechaza** que además se le pase `-s`: el
                # binario real corta con «cannot be used with». Sin esta
                # bandera, un turno que necesita escribir se queda esperando
                # una aprobación interactiva que nunca va a llegar en un
                # proceso sin terminal.
                argumentos.append("--approve-for-me")
            else:
                argumentos += ["-s", sandbox]
            if self.modelo:
                argumentos += ["-m", self.modelo]
            argumentos.append(peticion)

            entorno = dict(os.environ)
            if self.directorio_config:
                entorno["CODEX_HOME"] = self.directorio_config

            try:
                proceso = subprocess.run(
                    argumentos,
                    cwd=self.directorio,
                    capture_output=True,
                    text=True,
                    timeout=self.tiempo_limite,
                    stdin=subprocess.DEVNULL,
                    env=entorno,
                )
            except subprocess.TimeoutExpired as error:
                raise ErrorDeAgente(f"el agente superó {self.tiempo_limite} s") from error
            except FileNotFoundError as error:
                raise ErrorDeAgente(f"no se encontró el ejecutable «{self.ejecutable}»") from error

            eventos = self._leer_eventos(proceso.stdout)

            if not eventos:
                detalle = (proceso.stderr or proceso.stdout or "").strip()[:500]
                raise ErrorDeAgente(f"codex_salida_{proceso.returncode}: {detalle}")

            sesion_id = next(
                (e.get("thread_id") for e in eventos if e.get("type") == "thread.started"), None
            )
            evento_de_falla = next(
                (e for e in eventos if e.get("type") in TIPOS_DE_EVENTO_DE_FALLA), None
            )

            if evento_de_falla is not None:
                motivo = (evento_de_falla.get("message")
                          or (evento_de_falla.get("error") or {}).get("message")
                          or "el agente no completó el turno")
                return {
                    "estado": "fallida",
                    "resultado": motivo,
                    "sesion_id": sesion_id,
                    "costo_usd": 0.0,
                    "turnos": 1,
                }

            resultado = self._leer_ultimo_mensaje(archivo_salida)
            return {
                "estado": "completada",
                "resultado": resultado,
                "sesion_id": sesion_id,
                # Codex, autenticado con la suscripción de ChatGPT, no
                # publica un costo en dólares por turno como sí hace Claude
                # Code: no se inventa un número donde no hay ninguno.
                "costo_usd": 0.0,
                "turnos": 1,
            }

    @staticmethod
    def _leer_eventos(salida_estandar: str) -> list[dict[str, Any]]:
        """Cada línea de stdout es un evento JSON. Ignora las que no lo son.

        En la práctica, verificado contra el binario, stdout no trae nunca
        líneas sueltas —eso sale por stderr—, pero no cuesta nada blindarse.
        """
        eventos = []
        for linea in salida_estandar.splitlines():
            linea = linea.strip()
            if not linea:
                continue
            try:
                eventos.append(json.loads(linea))
            except json.JSONDecodeError:
                continue
        return eventos

    @staticmethod
    def _leer_ultimo_mensaje(archivo_salida: str) -> str:
        ruta = Path(archivo_salida)
        if not ruta.is_file():
            raise ErrorDeAgente("el agente terminó sin dejar un mensaje final")
        return ruta.read_text(encoding="utf-8", errors="replace").strip()
