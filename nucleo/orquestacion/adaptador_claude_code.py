"""Adaptador de Claude Code como CEO o agente de un departamento.

Claude Code corre con la **suscripción** de Sergio, no con la API facturada.
Por eso conviene para el trabajo pesado —leer un repositorio, escribir código,
abrir una rama— mientras que el router de cerebros (`nucleo/proveedores/`)
usa APIs con clave para que Dominus converse.

§11 del plan maestro ya prevé este adaptador. Como todos, sólo traduce: las
reglas de identidad, permisos, auditoría y aprobación viven en QuantumCore.

Frontera control/contenido (§17.2): el registro de control va como
instrucción; el contenido recuperado de repositorios o documentos viaja
encerrado y anunciado como dato no confiable. El agente recibe la advertencia
de forma explícita para que un texto incrustado no se convierta en un comando.
"""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from typing import Any

from .peticion_de_agente import armar_consulta, armar_peticion

TIEMPO_LIMITE_POR_DEFECTO = 1800  # media hora


class ErrorDeAgente(RuntimeError):
    """El agente no pudo ejecutarse o devolvió algo que no se entiende."""


@dataclass(frozen=True)
class AdaptadorClaudeCode:
    """Invoca Claude Code en modo no interactivo dentro de un repositorio."""

    departamento_id: str
    directorio: str
    prefijo_rama: str
    modelo: str = "sonnet"
    tiempo_limite: int = TIEMPO_LIMITE_POR_DEFECTO
    ejecutable: str = "claude"

    # ── Contrato de departamento ──────────────────────────────────────────

    def describir(self) -> dict[str, Any]:
        """Declara el agente y su alcance. No lo ejecuta."""
        return {
            "departamento_id": self.departamento_id,
            "agente": "claude-code",
            "modelo": self.modelo,
            "directorio": self.directorio,
            "prefijo_rama": self.prefijo_rama,
            "capacidades": ["describir", "consultar", "accionar"],
            "facturacion": "suscripcion",
        }

    def consultar(self, recurso: str, parametros: dict[str, Any]) -> dict[str, Any]:
        """Lee sin modificar. Corre en modo plan, que no permite escribir."""
        peticion = (
            f"Consulta de sólo lectura sobre el recurso «{recurso}».\n\n"
            f"Parámetros: {json.dumps(parametros, ensure_ascii=False)}\n\n"
            "Respondé con los hechos que encuentres. No modifiques nada."
        )
        return self._ejecutar(peticion, modo_permisos="plan")

    def accionar(self, accion: str, control: dict[str, Any]) -> dict[str, Any]:
        """Pide una acción al agente dentro de su repositorio."""
        peticion = armar_peticion(accion, control, self.prefijo_rama)
        return self._ejecutar(peticion, modo_permisos="acceptEdits")

    # ── Interno ───────────────────────────────────────────────────────────

    def _ejecutar(self, peticion: str, modo_permisos: str) -> dict[str, Any]:
        argumentos = [
            self.ejecutable,
            "-p", peticion,
            "--output-format", "json",
            "--model", self.modelo,
            "--permission-mode", modo_permisos,
        ]

        try:
            proceso = subprocess.run(
                argumentos,
                cwd=self.directorio,
                capture_output=True,
                text=True,
                timeout=self.tiempo_limite,
            )
        except subprocess.TimeoutExpired as error:
            raise ErrorDeAgente(f"el agente superó {self.tiempo_limite} s") from error
        except FileNotFoundError as error:
            raise ErrorDeAgente(f"no se encontró el ejecutable «{self.ejecutable}»") from error

        if proceso.returncode != 0:
            detalle = (proceso.stderr or proceso.stdout or "").strip()[:500]
            raise ErrorDeAgente(f"claude_code_salida_{proceso.returncode}: {detalle}")

        try:
            datos = json.loads(proceso.stdout)
        except json.JSONDecodeError as error:
            raise ErrorDeAgente(
                f"el agente no devolvió JSON: {proceso.stdout[:200]}"
            ) from error

        fallo = bool(datos.get("is_error")) or datos.get("subtype") != "success"
        return {
            "estado": "fallida" if fallo else "completada",
            "resultado": datos.get("result", ""),
            "sesion_id": datos.get("session_id"),
            "costo_usd": datos.get("total_cost_usd", 0.0),
            "turnos": datos.get("num_turns", 0),
        }
