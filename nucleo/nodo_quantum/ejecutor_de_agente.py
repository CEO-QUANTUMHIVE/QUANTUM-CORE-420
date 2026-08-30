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

    Para un mismo ``(departamento, tipo)`` se puede registrar más de un
    adaptador: quedan como una **cadena de respaldo** en el orden en que se
    registraron. El ejecutor la recorre y, si un agente falla sin dejar nada
    escrito —una suscripción sin cuota, una CLI que no está instalada—, pasa al
    siguiente. Es el fallback por cuota que OmniRoute no da: OmniRoute enruta
    modelos de API, no CLIs de código que escriben archivos.
    """

    adaptadores: dict[tuple[str, str], list[AdaptadorDeDepartamento]] = field(
        default_factory=dict
    )
    accion_por_defecto: str = "ejecutar_trabajo"

    def registrar(
        self,
        departamento_id: str,
        adaptador: AdaptadorDeDepartamento,
        tipo_trabajo: str = "*",
    ) -> None:
        if not isinstance(adaptador, AdaptadorDeDepartamento):
            raise TypeError("el adaptador no cumple AdaptadorDeDepartamento")
        # Se agrega al final: registrar dos veces el mismo par arma la cadena
        # de respaldo en orden. El primero es el preferido; el resto, respaldo.
        self.adaptadores.setdefault((str(departamento_id), str(tipo_trabajo)), []).append(
            adaptador
        )

    def ejecutar(self, trabajo: dict[str, Any]) -> dict[str, Any]:
        departamento = str(trabajo.get("departamento_id") or "")
        tipo = str(
            trabajo.get("tipo_trabajo")
            or (trabajo.get("instruccion_control") or {}).get("tipo_trabajo")
            or ""
        )
        cadena = self._resolver(departamento, tipo)
        if not cadena:
            raise DepartamentoSinAdaptador(
                f"este nodo no atiende al departamento {departamento or '(vacío)'}"
                + (f" con tipo «{tipo}»" if tipo else "")
            )

        control = trabajo.get("instruccion_control") or {}
        accion = str(control.get("accion") or trabajo.get("titulo") or self.accion_por_defecto)
        carga = self._carga(trabajo, control)

        saltados: list[dict[str, Any]] = []
        for indice, adaptador in enumerate(cadena):
            es_ultimo = indice == len(cadena) - 1
            try:
                salida = adaptador.accionar(accion, carga)
            except Exception as error:  # noqa: BLE001 — se prueba el siguiente
                # Un solo adaptador que revienta se comporta como siempre: la
                # excepción sube y el nodo la registra. Con cadena, en cambio,
                # una CLI que no está no puede tumbar el trabajo entero.
                if es_ultimo and not saltados:
                    raise
                saltados.append(
                    self._salto(adaptador, f"{type(error).__name__}: {error}")
                )
                continue

            estado = str(salida.get("estado") or "completada").strip().lower()
            # Un fallo sin commit es un agente que no dejó nada: se prueba el
            # siguiente. Un fallo CON commit ya escribió: encadenar lo pisaría,
            # así que se corta y se devuelve tal cual.
            sin_trabajo = estado == "fallida" and not salida.get("commit")
            if not sin_trabajo:
                return self._formar_resultado(adaptador, salida, trabajo, saltados)

            saltados.append(self._salto(adaptador, str(salida.get("resultado") or "sin_cambios")))

        # Ninguno de la cadena pudo. Se devuelve un fallo con el rastro de todos
        # los intentos, para que el nodo lo marque fallido (ver trampa 29) con
        # un motivo que diga qué se probó.
        motivo = "; ".join(f"{s['agente']}: {s['motivo']}" for s in saltados)
        sintetico = {"estado": "fallida", "resultado": f"ningún agente pudo — {motivo}"}
        return self._formar_resultado(cadena[-1], sintetico, trabajo, saltados)

    def _formar_resultado(
        self,
        adaptador: AdaptadorDeDepartamento,
        salida: dict[str, Any],
        trabajo: dict[str, Any],
        saltados: list[dict[str, Any]],
    ) -> dict[str, Any]:
        evidencias = self._evidencias(trabajo, salida)
        # Cada agente que se saltó queda escrito: por qué falló y quién era.
        evidencias += [
            {"tipo": "agente_saltado", "agente": s["agente"], "motivo": s["motivo"]}
            for s in saltados
        ]
        return {
            "estado": salida.get("estado", "completada"),
            "resumen": salida.get("resultado", ""),
            "evidencias": evidencias,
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
                "segundos": salida.get("segundos", 0),
                "modelo": salida.get("modelo"),
                "proveedor": salida.get("proveedor"),
                # Los agentes que se probaron y no pudieron, para la cola.
                "agentes_saltados": saltados,
            },
        }

    @staticmethod
    def _salto(adaptador: AdaptadorDeDepartamento, motivo: str) -> dict[str, str]:
        try:
            agente = adaptador.describir().get("agente") or type(adaptador).__name__
        except Exception:  # noqa: BLE001 — un describir roto no puede tapar el motivo
            agente = type(adaptador).__name__
        return {"agente": str(agente), "motivo": motivo[:300]}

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
    ) -> list[AdaptadorDeDepartamento]:
        """La cadena específica del tipo, o la del comodín. Vacía si no hay."""
        if tipo:
            clave = (departamento, tipo)
            if self.adaptadores.get(clave):
                return self.adaptadores[clave]
        return self.adaptadores.get((departamento, "*"), [])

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
