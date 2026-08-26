"""Adaptador de DeepSeek Harness (`dsh`) como agente de un departamento.

Cierra un casillero que faltaba. Hasta acá había dos clases de worker y
ninguna cubría lo barato *y* lo capaz al mismo tiempo:

| Adaptador          | Barato | ¿Ejecuta comandos? |
|--------------------|--------|--------------------|
| `ModeloDirecto`    | sí     | **no**             |
| `ClaudeCode`       | no     | sí                 |
| `Harness` (esto)   | sí     | sí                 |

`dsh` es agnóstico de modelo por diseño —los proveedores se enchufan en su
propio *seam*— y trae sandbox con shell y edición de archivos. Eso permite
mandarle trabajo `pesado` o de `pruebas` sin gastar créditos de suscripción.

Se lo invoca igual que a los otros CLI: subproceso, modo headless, una
sesión que imprime la respuesta final y termina. Como todos los adaptadores,
esto **sólo traduce**: identidad, permisos, auditoría y aprobación viven en
QuantumCore (§17.2). No se adopta su bucle de agente, ni su log de sesión,
ni su despacho de subagentes: de eso ya se ocupa el orquestador.

Aviso de madurez: `dsh` está en *developer preview* (v0.1) y sus autores
avisan que va a haber cambios que rompen compatibilidad. Por eso acá se
consume la superficie más chica y estable posible —un comando y su salida de
texto— y no sus contratos internos de plugins.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from typing import Any

from .peticion_de_agente import armar_consulta, armar_peticion

TIEMPO_LIMITE_POR_DEFECTO = 1800  # media hora
PERFIL_HEADLESS = "headless"


class ErrorDeAgente(RuntimeError):
    """El agente no pudo ejecutarse o devolvió algo que no se entiende."""


class LecturaNoGarantizada(RuntimeError):
    """Se pidió una consulta y no hay un perfil que impida escribir."""


@dataclass(frozen=True)
class AdaptadorHarness:
    """Invoca `dsh` en modo headless dentro del repositorio del departamento."""

    departamento_id: str
    directorio: str
    prefijo_rama: str
    perfil: str = PERFIL_HEADLESS
    # `dsh` no documenta un perfil que impida escribir. Mientras no exista uno,
    # `consultar` se niega en vez de prometer algo que no puede cumplir.
    perfil_lectura: str | None = None
    tiempo_limite: int = TIEMPO_LIMITE_POR_DEFECTO
    ejecutable: str = "dsh"

    # ── Contrato de departamento ──────────────────────────────────────────

    def describir(self) -> dict[str, Any]:
        """Declara el agente y su alcance. No lo ejecuta."""
        return {
            "departamento_id": self.departamento_id,
            "agente": "harness",
            "modelo": None,  # lo resuelve la configuración de dsh, no esto
            "directorio": self.directorio,
            "prefijo_rama": self.prefijo_rama,
            "perfil": self.perfil,
            "capacidades": ["describir", "consultar", "accionar"],
            "facturacion": "clave_de_api",
        }

    def consultar(self, recurso: str, parametros: dict[str, Any]) -> dict[str, Any]:
        """Lee sin modificar, si y sólo si hay un perfil que lo garantice.

        El contrato promete que esto no cambia estado. Pedirlo por prompt no
        es una garantía: un agente con shell puede escribir igual. Sin un
        perfil que lo impida de verdad, negarse es la única respuesta honesta.
        """
        if not self.perfil_lectura:
            raise LecturaNoGarantizada(
                "AdaptadorHarness no tiene perfil de sólo lectura configurado: "
                "«consultar» promete no modificar estado y dsh en modo headless "
                "puede escribir. Declará «perfil_lectura» con un perfil que "
                "restrinja las herramientas, o usá otro adaptador para leer."
            )
        return self._ejecutar(armar_consulta(recurso, parametros), self.perfil_lectura)

    def accionar(self, accion: str, control: dict[str, Any]) -> dict[str, Any]:
        """Pide una acción al agente dentro de su repositorio."""
        return self._ejecutar(
            armar_peticion(accion, control, self.prefijo_rama), self.perfil
        )

    # ── Interno ───────────────────────────────────────────────────────────

    def _ejecutar(self, peticion: str, perfil: str) -> dict[str, Any]:
        # La petición va como argumento posicional al final, sin pasar por un
        # shell: nada de lo que traiga el texto se interpreta como comando.
        argumentos = [self.ejecutable, "--profile", perfil, peticion]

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
            raise ErrorDeAgente(
                f"no se encontró el ejecutable «{self.ejecutable}»; "
                "se instala con «npm i -g @deepseek-ai/dsh»"
            ) from error

        if proceso.returncode != 0:
            detalle = (proceso.stderr or proceso.stdout or "").strip()[:500]
            raise ErrorDeAgente(f"harness_salida_{proceso.returncode}: {detalle}")

        # El modo headless imprime la respuesta final y termina: no hay JSON,
        # ni identificador de sesión, ni métricas de consumo. Declararlos en
        # cero es honesto; inventarlos ensuciaría `costos`.
        return {
            "estado": "completada",
            "resultado": (proceso.stdout or "").strip(),
            "sesion_id": None,
            "costo_usd": 0.0,
            "tokens_entrada": 0,
            "tokens_salida": 0,
        }
