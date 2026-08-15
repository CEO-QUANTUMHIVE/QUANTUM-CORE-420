"""Ejecutor que le da cuerpo a un CEO departamental.

`NodoQuantum` reclama un trabajo y se lo pasa a un `EjecutorContenido`. Este
ejecutor traduce ese trabajo a una llamada al adaptador del departamento
—Claude Code local, OpenCode por SSH, lo que sea— y devuelve la evidencia.

Es la pieza que convierte una fila de la base en trabajo real: hasta acá el
CEO era una identidad autorizada; con esto tiene con qué trabajar.

La conexión sigue saliendo desde el nodo (§5.5): nadie entra a esta máquina,
el nodo consulta y ejecuta. El contenido del trabajo nunca se interpreta como
comando; se lo entrega al adaptador, que lo transporta marcado como dato.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from nucleo.orquestacion.adaptador_departamento import AdaptadorDeDepartamento


class DepartamentoSinAdaptador(KeyError):
    """Llegó un trabajo de un departamento que no tiene agente en este nodo."""


@dataclass
class EjecutorDeAgente:
    """Enruta cada trabajo al adaptador del departamento que lo pidió.

    Un nodo puede alojar los agentes de varios departamentos: el mapa dice
    cuál atiende cada uno. Si llega un trabajo de un departamento que este
    nodo no atiende, se rechaza en vez de improvisar.
    """

    adaptadores: dict[str, AdaptadorDeDepartamento] = field(default_factory=dict)
    accion_por_defecto: str = "ejecutar_trabajo"

    def registrar(self, departamento_id: str, adaptador: AdaptadorDeDepartamento) -> None:
        if not isinstance(adaptador, AdaptadorDeDepartamento):
            raise TypeError("el adaptador no cumple AdaptadorDeDepartamento")
        self.adaptadores[str(departamento_id)] = adaptador

    def ejecutar(self, trabajo: dict[str, Any]) -> dict[str, Any]:
        departamento = str(trabajo.get("departamento_id") or "")
        adaptador = self.adaptadores.get(departamento)
        if adaptador is None:
            raise DepartamentoSinAdaptador(
                f"este nodo no atiende al departamento {departamento or '(vacío)'}"
            )

        control = trabajo.get("instruccion_control") or {}
        accion = str(control.get("accion") or trabajo.get("titulo") or self.accion_por_defecto)

        salida = adaptador.accionar(accion, self._carga(trabajo, control))

        return {
            "estado": salida.get("estado", "completada"),
            "resumen": salida.get("resultado", ""),
            "evidencias": self._evidencias(trabajo, salida),
            "resultado": {
                # El protocolo no obliga a declarar `agente`; si el adaptador
                # no lo dice, sirve su tipo para saber quién ejecutó.
                "agente": adaptador.describir().get("agente") or type(adaptador).__name__,
                "sesion_id": salida.get("sesion_id"),
                "costo_usd": salida.get("costo_usd", 0.0),
            },
        }

    # ── Interno ───────────────────────────────────────────────────────────

    @staticmethod
    def _carga(trabajo: dict[str, Any], control: dict[str, Any]) -> dict[str, Any]:
        """Arma la carga respetando la separación control / contenido.

        Si el trabajo ya viene con la estructura del ConstructorDeContexto, se
        respeta tal cual. Si no, se envuelve: el control va como control y lo
        demás como dato.
        """
        if "control" in control or "contenido_no_confiable" in control:
            return control
        return {
            "control": control,
            "contenido_no_confiable": trabajo.get("contenido_no_confiable") or (),
            "fuentes": trabajo.get("fuentes") or (),
        }

    @staticmethod
    def _evidencias(trabajo: dict[str, Any], salida: dict[str, Any]) -> list[dict[str, Any]]:
        """La evidencia mínima de una entrega: qué hizo el agente y dónde.

        La rama y el commit reales los confirma la reconciliación con Git
        (Fase 4); acá se registra lo que el agente reporta, sin darlo por
        verificado.
        """
        evidencias: list[dict[str, Any]] = [
            {"tipo": "ejecucion_agente", "resultado": salida.get("estado", "")},
        ]
        rama = (trabajo.get("instruccion_control") or {}).get("rama")
        if rama:
            evidencias.append({"tipo": "rama", "nombre": rama, "verificada": False})
        if salida.get("sesion_id"):
            evidencias.append({"tipo": "sesion_agente", "id": salida["sesion_id"]})
        return evidencias
