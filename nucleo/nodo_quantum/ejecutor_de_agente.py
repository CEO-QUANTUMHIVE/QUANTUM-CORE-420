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
    """Enruta cada trabajo al adaptador adecuado según departamento y tipo.

    Un nodo puede alojar los agentes de varios departamentos, y dentro de un
    mismo departamento puede haber distintos adaptadores según el tipo de
    trabajo —Claude Code para lo pesado, Codex para programar, OpenCode para
    lo repetitivo—. La clave del mapa es ``(departamento_id, tipo_trabajo)``;
    ``tipo_trabajo`` es ``"*"`` para el adaptador por defecto del departamento.

    Si llega un trabajo sin un adaptador específico para su tipo, se usa el
    comodín ``"*"`` del mismo departamento. Si tampoco existe, se rechaza.
    """

    adaptadores: dict[tuple[str, str], AdaptadorDeDepartamento] = field(default_factory=dict)
    accion_por_defecto: str = "ejecutar_trabajo"

    def registrar(
        self,
        departamento_id: str,
        adaptador: AdaptadorDeDepartamento,
        tipo_trabajo: str = "*",
    ) -> None:
        if not isinstance(adaptador, AdaptadorDeDepartamento):
            raise TypeError("el adaptador no cumple AdaptadorDeDepartamento")
        self.adaptadores[(str(departamento_id), str(tipo_trabajo))] = adaptador

    def ejecutar(self, trabajo: dict[str, Any]) -> dict[str, Any]:
        departamento = str(trabajo.get("departamento_id") or "")
        tipo = str(
            trabajo.get("tipo_trabajo")
            or (trabajo.get("instruccion_control") or {}).get("tipo_trabajo")
            or ""
        )
        adaptador = self._resolver(departamento, tipo)
        if adaptador is None:
            raise DepartamentoSinAdaptador(
                f"este nodo no atiende al departamento {departamento or '(vacío)'}"
                + (f" con tipo «{tipo}»" if tipo else "")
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
                # Consumo medible, para `registrar_costo`. Los adaptadores que
                # no lo reportan quedan en 0/None.
                "tokens_entrada": salida.get("tokens_entrada", 0),
                "tokens_salida": salida.get("tokens_salida", 0),
                "modelo": salida.get("modelo"),
                "proveedor": salida.get("proveedor"),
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

    def _resolver(
        self, departamento: str, tipo: str
    ) -> AdaptadorDeDepartamento | None:
        """Busca el adaptador específico, luego el comodín del departamento."""
        if tipo:
            clave = (departamento, tipo)
            if clave in self.adaptadores:
                return self.adaptadores[clave]
        return self.adaptadores.get((departamento, "*"))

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
